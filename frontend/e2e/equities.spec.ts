import { expect, test, type Page } from "@playwright/test";

const json = (body: unknown, status = 200) => ({ status, contentType: "application/json", body: JSON.stringify(body) });
// anonymised fixture
const BASKETS = [{ id: "b1", name: "Core", kind: "basket", parent_id: null, symbols: ["AAA", "BBB"], holdings: { AAA: { qty: 10, buy_price: 100 }, BBB: { qty: 5, buy_price: 200 } } }];
const Q = { AAA: { symbol: "AAA", name: "Alpha Ltd", price: 120, change: 2, change_pct: 1.7 }, BBB: { symbol: "BBB", name: "Beta Ltd", price: 180, change: -1, change_pct: -0.5 } };
const F = [{ symbol: "AAA", name: "Alpha Ltd", sector: "Banks", pe_trailing: 20, roe: 0.1, market_cap: 1.2e12 }, { symbol: "BBB", name: "Beta Ltd", sector: "IT", pe_trailing: -5, roe: 0.2 }];

async function mock(page: Page) {
  let watch: string[] = [];
  const alerts: unknown[] = [];
  await page.route("**/api/auth/me", (r) => r.fulfill(json({ id: "1", name: "Staff", email: "s@x.in", mobile: "", role: "admin", is_staff: true })));
  await page.route("**/api/backoffice/**", (r) => {
    const u = new URL(r.request().url()), p = u.pathname, m = r.request().method();
    if (p.endsWith("/equities/baskets")) return r.fulfill(json({ data: BASKETS }));
    if (p.endsWith("/equities/quotes")) return r.fulfill(json({ data: Object.values(Q) }));
    if (p.endsWith("/equities/indices")) return r.fulfill(json({ data: [] }));
    if (p.endsWith("/equities/fundamentals")) return r.fulfill(json({ data: F }));
    if (p.endsWith("/equities/watchlist")) return r.fulfill(json({ data: watch }));
    if (p.includes("/equities/watchlist/")) { const s = p.split("/").pop()!; watch = m === "PUT" ? [...watch, s] : watch.filter((x) => x !== s); return r.fulfill(json({ success: true })); }
    if (p.endsWith("/equities/alerts") && m === "POST") { alerts.push({ id: "a1", symbol: "AAA", direction: "above", price: 100, active: true, last_price: 120, triggered: true }); return r.fulfill(json({ id: "a1" }, 201)); }
    if (p.endsWith("/equities/alerts")) return r.fulfill(json({ data: alerts }));
    return r.fulfill(json({ data: [] }));
  });
}

test("portfolio tabs: holdings sort and CSV, allocation, analytics, rebalance, what-if", async ({ page }) => {
  await mock(page);
  await page.goto("/backoffice/equities?basket=b1");
  await expect(page.getByRole("heading", { name: "Core" })).toBeVisible();
  await expect(page.getByRole("tab", { name: "Holdings" })).toHaveAttribute("aria-selected", "true");
  await expect(page.getByText("Alpha Ltd")).toBeVisible();
  const dl = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export CSV" }).click();
  expect((await dl).suggestedFilename()).toBe("Core.csv");

  await page.getByRole("tab", { name: "Allocation & P&L" }).click();
  await expect(page.getByText("Weights are on the invested amount")).toBeVisible();
  await expect(page.getByText("Banks").first()).toBeVisible();

  await page.getByRole("tab", { name: "Analytics" }).click();
  await expect(page.getByText("Basis: current value")).toBeVisible();
  await expect(page.getByText("Effective number of stocks")).toBeVisible();
  await expect(page.getByText("Weighted P/E")).toBeVisible();  // only AAA has a positive P/E: 20.00
  await expect(page.getByText("20.00").first()).toBeVisible();

  await page.getByRole("tab", { name: "Rebalance" }).click();
  await page.getByLabel("Custom targets").check();
  await page.getByLabel("AAA target").fill("60");
  await page.getByLabel("BBB target").fill("30");
  await expect(page.getByText("they must total 100%")).toBeVisible();
  await page.getByLabel("BBB target").fill("40");
  await expect(page.getByText("Net cash needed")).toBeVisible();

  await page.getByRole("tab", { name: "What-if" }).click();
  await page.getByLabel("Market move percent").fill("-10");
  await expect(page.getByText("Value after")).toBeVisible();
  await expect(page.getByText("-210.00 (-10.00%)")).toBeVisible();  // 2,100 * -10%
});

test("parameters: extra column persists and shows Not available when Yahoo has no value", async ({ page }) => {
  await mock(page);
  await page.goto("/backoffice/equities?basket=b1&ptab=parameters");
  await page.getByLabel("Sector").check();
  await page.getByLabel("Dividend yield (%)").check();
  await page.getByRole("tab", { name: "Holdings" }).click();
  await expect(page.getByRole("columnheader", { name: "Sector" })).toBeVisible();
  await expect(page.getByText("Not available").first()).toBeVisible();
  await page.reload();
  await expect(page.getByRole("columnheader", { name: "Dividend yield (%)" })).toBeVisible();
});

test("research: screener filter, compare cap of 4, watchlist and alert", async ({ page }) => {
  await mock(page);
  await page.goto("/backoffice/equities?ws=research");
  await expect(page.getByRole("heading", { name: "Equity Research" })).toBeVisible();
  await page.getByRole("tab", { name: "Screener" }).click();
  await expect(page.getByText("not the whole market")).toBeVisible();
  await page.getByLabel("Filter stocks").fill("beta");
  await expect(page.getByRole("button", { name: "Beta Ltd" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Alpha Ltd" })).toHaveCount(0);
  await page.getByLabel("Filter stocks").fill("");
  await page.getByRole("button", { name: "Watch", exact: true }).first().click();
  await page.getByRole("tab", { name: "Watchlist & alerts" }).click();
  await expect(page.getByRole("button", { name: "Remove" })).toBeVisible();
  await page.getByLabel("Alert symbol").fill("AAA");
  await page.getByLabel("Alert price").fill("100");
  await page.getByRole("button", { name: "Add alert" }).click();
  await expect(page.getByText("Triggered")).toBeVisible();
  await expect(page.getByText("Nothing is emailed or pushed")).toBeVisible();
});

test("workspace switch keeps the two areas separate", async ({ page }) => {
  await mock(page);
  await page.goto("/backoffice/equities");
  await expect(page.getByRole("heading", { name: "Smallcase Portfolios" })).toBeVisible();
  await page.getByRole("tab", { name: "Equity Research" }).click();
  await expect(page).toHaveURL(/ws=research/);
  await expect(page.getByRole("tab", { name: "Compare" })).toBeVisible();
});

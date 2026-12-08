import { expect, test } from "@playwright/test";
import { parentPath, sectionHome } from "../lib/nav";

test("back fallbacks never point at a missing route", () => {
  expect(parentPath("/learn/ppf")).toBe("/learn");
  expect(parentPath("/funds/128628")).toBe("/");
  expect(parentPath("/plan/new")).toBe("/account/plans");
  expect(parentPath("/backoffice/crm/leads/7")).toBe("/backoffice/crm");
  expect(parentPath("/portal/abc/goals")).toBe("/portal/abc");
  expect(parentPath("/portal/abc")).toBe("/");
  expect(sectionHome("/portal/abc/goals")).toBe("/portal/abc");
  expect(sectionHome("/backoffice/settings/ai")).toBe("/backoffice");
});

test.use({ viewport: { width: 375, height: 812 } });

test("phone: back and home work from a deep link and after in-app navigation", async ({ page }) => {
  const nav = page.getByRole("navigation", { name: "Page navigation" });
  await page.goto("/learn/ppf");
  await nav.getByRole("button", { name: "Back" }).click();
  await page.waitForURL(/\/learn$/);
  await page.locator('[data-instrument="ppf"]').click();
  await page.waitForURL(/\/learn\/ppf$/);
  await nav.getByRole("button", { name: "Back" }).click();
  await page.waitForURL(/\/learn$/);
  await nav.getByRole("link", { name: "Home" }).click();
  await page.waitForURL(/:3000\/$/);
  await expect(nav).toHaveCount(0);
});

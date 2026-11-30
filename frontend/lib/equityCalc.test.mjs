import test from "node:test";
import assert from "node:assert/strict";
import { rowsOf, totals, weights, effectiveN, sectorWeights, weightedPE, weightedMean, rebalance, whatIf, sma, rsi, macd } from "./equityCalc.mjs";

// anonymised fixture: three stocks
const syms = ["AAA", "BBB", "CCC"];
const hold = { AAA: { qty: 10, buy_price: 100 }, BBB: { qty: 5, buy_price: 200 }, CCC: { qty: 0, buy_price: 50 } };
const quotes = { AAA: { price: 120, change: 2 }, BBB: { price: 180, change: -1 }, CCC: { price: 60, change: 1 } };
const sectors = { AAA: "Banks", BBB: "IT" };
const ratios = { AAA: { pe: 20, roe: 10 }, BBB: { pe: -5, roe: 20 }, CCC: { pe: 10 } };
const rows = rowsOf(syms, hold, quotes, sectors, ratios);

test("invested, value, today, pnl per row", () => {
  assert.equal(rows[0].invested, 1000); assert.equal(rows[0].value, 1200); assert.equal(rows[0].today, 20); assert.equal(rows[0].pnl, 200);
  assert.equal(rows[1].pnl, -100);
});

test("totals; zero shares and empty portfolio", () => {
  const t = totals(rows);
  assert.equal(t.invested, 2000); assert.equal(t.value, 2100); assert.equal(t.pnl, 100); assert.equal(t.pnlPct, 5);
  const e = totals([]);
  assert.equal(e.invested, 0); assert.equal(e.pnlPct, null); assert.equal(e.hasValue, false);
  assert.equal(totals(rowsOf(["X"], { X: { qty: 0, buy_price: 10 } }, { X: { price: 5 } })).pnlPct, null);
});

test("weights use the chosen basis and sum to 100", () => {
  const w = weights(rows, "invested");
  assert.equal(Math.round(w[0] + w[1] + w[2]), 100); assert.equal(w[0], 50);
  assert.deepEqual(weights([], "value"), []);
  assert.deepEqual(weights(rowsOf(["X"], {}, {}), "invested"), [null]);
});

test("effective number of stocks", () => {
  assert.equal(effectiveN([50, 50]), 2);
  assert.equal(effectiveN([100]), 1);
  assert.equal(effectiveN([]), null);
  assert.equal(effectiveN([null]), null);
});

test("sector weights keep unknown sector separate", () => {
  const s = sectorWeights(rows, "invested");
  assert.deepEqual(s.map((x) => x.sector), ["Banks", "IT"]); // zero-share CCC adds no bucket
  const u = sectorWeights(rowsOf(["X"], { X: { qty: 1, buy_price: 10 } }, {}));
  assert.deepEqual(u, [{ sector: "Not available", weight: 100 }]);
});

test("weighted P/E skips negative and missing P/E", () => {
  // only AAA has a positive PE and value
  assert.equal(weightedPE(rows), 20);
  assert.equal(weightedPE(rowsOf(["B"], { B: { qty: 1, buy_price: 1 } }, { B: { price: 10 } }, {}, { B: { pe: -3 } })), null);
  assert.equal(weightedPE([]), null);
});

test("value-weighted mean skips missing", () => {
  assert.equal(weightedMean(rows, "roe"), (1200 * 10 + 900 * 20) / 2100);
  assert.equal(weightedMean([], "roe"), null);
});

test("rebalance: whole shares, sells ceil capped, buys floor", () => {
  const eq = rebalance(rows.slice(0, 2)); // equal weight: AAA 1200 -> 1050 = sell ceil(150/120)=2; BBB buy floor(150/180)=0
  assert.equal(eq.lines[0].shares, -2); assert.equal(eq.lines[1].side, "hold");
  const r = rebalance(rows.slice(0, 2), { AAA: 40, BBB: 60 }); // AAA -360 -> sell 3, BBB +360 -> buy 2
  assert.equal(r.ok, true);
  assert.equal(r.lines[0].shares, -3); assert.equal(r.lines[1].shares, 2);
});

test("rebalance: custom targets must total 100", () => {
  assert.equal(rebalance(rows.slice(0, 2), { AAA: 60, BBB: 30 }).ok, false);
  assert.equal(rebalance(rows.slice(0, 2), { AAA: 60.05, BBB: 40 }).ok, true);
});

test("rebalance: empty, unpriced", () => {
  assert.equal(rebalance([]).ok, false);
  const un = rowsOf(["X"], { X: { qty: 3, buy_price: 1 } }, {});
  assert.equal(rebalance(un).ok, false);
});

test("what-if: shock and sector extra; missing price untouched", () => {
  const w = whatIf(rows, -10, "IT", -5);
  assert.equal(w.lines[0].after, 1200 * 0.9);
  assert.equal(w.lines[1].after, 900 * 0.85);
  assert.equal(whatIf([], 10).changePct, null);
  assert.equal(whatIf(rowsOf(["X"], { X: { qty: 1, buy_price: 1 } }, {}), 10).lines[0].after, null);
});

test("technicals", () => {
  const up = Array.from({ length: 60 }, (_, i) => 100 + i);
  assert.equal(sma(up, 5), 157);
  assert.equal(sma([1, 2], 5), null);
  assert.equal(rsi(up), 100);
  assert.equal(rsi([1, 2, 3]), null);
  assert.ok(macd(up).macd > 0);
  assert.equal(macd([1, 2, 3]), null);
});

import { compactInr } from "./equityCalc.mjs";
test("compact rupees", () => {
  assert.equal(compactInr(1.343e12), "₹1.34 lakh crore");
  assert.equal(compactInr(4.4e9), "₹440 Cr");
  assert.equal(compactInr(250000), "₹2.50 Lakh");
  assert.equal(compactInr(999), "₹999");
  assert.equal(compactInr(null), "Not available");
  assert.equal(compactInr(-2e7), "-₹2 Cr");
});

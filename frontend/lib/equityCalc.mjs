// Pure portfolio maths for the equities workspace. No I/O. Missing data stays null; nothing is invented.
// Bases: holdings / allocation / sector weights use INVESTED amount; analytics concentration, rebalance and what-if use CURRENT VALUE.

const n = (v) => (typeof v === "number" && Number.isFinite(v) ? v : null);
const sum = (a) => a.reduce((s, x) => s + x, 0);

/** One row per symbol: invested = qty x buy, value = qty x price, today = qty x day change. Any missing input gives null for what depends on it. */
export function rowsOf(symbols, holdings, quotes, sectors = {}, ratios = {}) {
  return symbols.map((sym) => {
    const h = holdings[sym] ?? {}, q = quotes[sym] ?? {}, qty = n(h.qty), buy = n(h.buy_price), price = n(q.price), chg = n(q.change);
    const invested = qty != null && buy != null ? qty * buy : null;
    const value = qty != null && price != null ? qty * price : null;
    return {
      sym, qty, buy, price, invested, value,
      today: qty != null && chg != null ? qty * chg : null,
      pnl: invested != null && value != null ? value - invested : null,
      sector: sectors[sym] ?? null,
      pe: n(ratios[sym]?.pe), peg: n(ratios[sym]?.peg), ratios: ratios[sym] ?? {},
    };
  });
}

export function totals(rows) {
  const priced = rows.filter((r) => r.pnl != null);
  const invested = sum(rows.map((r) => r.invested ?? 0));
  const value = sum(rows.map((r) => r.value ?? 0));
  const cost = sum(priced.map((r) => r.invested));
  const pnl = sum(priced.map((r) => r.pnl));
  return { invested, value, today: sum(rows.map((r) => r.today ?? 0)), pnl, cost, pnlPct: cost > 0 ? (pnl / cost) * 100 : null, hasValue: rows.some((r) => r.value != null), count: rows.length };
}

/** Weight (%) of each row on the chosen basis ("invested" | "value"). Rows without the basis amount get null. */
export function weights(rows, basis = "invested") {
  const tot = sum(rows.map((r) => r[basis] ?? 0));
  return rows.map((r) => (tot > 0 && r[basis] != null ? (r[basis] / tot) * 100 : null));
}

/** Effective number of stocks = 1 / sum(w^2), w as fractions. Null when there is no weight. */
export function effectiveN(w) {
  const s = sum(w.filter((x) => x != null).map((x) => (x / 100) ** 2));
  return s > 0 ? 1 / s : null;
}

/** Sector -> weight (%). Unknown sector is its own bucket "Not available", never guessed. */
export function sectorWeights(rows, basis = "invested") {
  const w = weights(rows, basis), out = new Map();
  rows.forEach((r, i) => { if (w[i] != null && w[i] > 0) out.set(r.sector || "Not available", (out.get(r.sector || "Not available") ?? 0) + w[i]); });
  return [...out].map(([sector, weight]) => ({ sector, weight })).sort((a, b) => b.weight - a.weight);
}

/** Portfolio P/E = value of positive-P/E holdings / sum(value / P/E). Negative or missing P/E excluded. Null when nothing qualifies. */
export function weightedPE(rows) {
  const ok = rows.filter((r) => r.value != null && r.value > 0 && r.pe != null && r.pe > 0);
  const d = sum(ok.map((r) => r.value / r.pe));
  return d > 0 ? sum(ok.map((r) => r.value)) / d : null;
}

/** Value-weighted mean of a ratio (e.g. ROE). Rows missing the ratio or the value are skipped; null when none. */
export function weightedMean(rows, key, { positiveOnly = false } = {}) {
  const ok = rows.filter((r) => r.value != null && r.value > 0 && n(r.ratios[key] ?? r[key]) != null && (!positiveOnly || (r.ratios[key] ?? r[key]) > 0));
  const v = sum(ok.map((r) => r.value));
  return v > 0 ? sum(ok.map((r) => r.value * (r.ratios[key] ?? r[key]))) / v : null;
}

/**
 * Whole-share rebalance on current value. targets: {sym: pct} or null for equal weight. Custom targets must total 100 (+-0.1).
 * Sells round up (capped at held), buys round down. Excludes fees, taxes and price impact. Places no orders.
 */
/** @param {any[]} rows @param {Record<string, number> | null} [targets] */
export function rebalance(rows, targets = null) {
  const held = rows.filter((r) => r.qty != null);
  const total = sum(held.map((r) => r.value ?? 0));
  if (!held.length || total <= 0) return { ok: false, error: "No priced holdings to rebalance.", lines: [] };
  const t = {};
  if (targets) {
    const s = sum(held.map((r) => Number(targets[r.sym]) || 0));
    if (Math.abs(s - 100) > 0.1) return { ok: false, error: `Targets total ${s.toFixed(2)}%, they must total 100%.`, lines: [] };
    held.forEach((r) => { t[r.sym] = Number(targets[r.sym]) || 0; });
  } else held.forEach((r) => { t[r.sym] = 100 / held.length; });
  const lines = held.map((r) => {
    const tv = (total * t[r.sym]) / 100;
    if (r.price == null || r.price <= 0 || r.value == null) return { sym: r.sym, target: t[r.sym], current: null, shares: 0, side: "none", note: "No price, cannot size." };
    const diff = tv - r.value;
    const sh = diff < 0 ? -Math.min(r.qty, Math.ceil(-diff / r.price)) : Math.floor(diff / r.price);
    return { sym: r.sym, target: t[r.sym], current: (r.value / total) * 100, shares: sh, side: sh > 0 ? "buy" : sh < 0 ? "sell" : "hold", amount: sh * r.price };
  });
  const net = sum(lines.map((l) => l.amount ?? 0));
  return { ok: true, lines, total, net };
}

/** Linear price shock (%) on every stock, plus an optional extra move (%) for one sector. A what-if, not a forecast. */
/** @param {any[]} rows @param {number} [shockPct] @param {string | null} [sector] @param {number} [extraPct] */
export function whatIf(rows, shockPct = 0, sector = null, extraPct = 0) {
  const lines = rows.map((r) => {
    if (r.value == null || r.price == null) return { sym: r.sym, before: r.value, after: null, move: null };
    const move = Number(shockPct) + (sector && r.sector === sector ? Number(extraPct) : 0);
    const after = r.value * (1 + move / 100);
    return { sym: r.sym, before: r.value, after, move };
  });
  const before = sum(lines.map((l) => l.before ?? 0)), after = sum(lines.map((l) => l.after ?? l.before ?? 0));
  return { lines, before, after, change: after - before, changePct: before > 0 ? ((after - before) / before) * 100 : null };
}

// ---- technicals from closing prices (oldest first) ----
export const sma = (c, p) => (c.length >= p ? sum(c.slice(-p)) / p : null);

export function rsi(c, p = 14) {
  if (c.length <= p) return null;
  let g = 0, l = 0;
  for (let i = 1; i <= p; i++) { const d = c[i] - c[i - 1]; if (d >= 0) g += d; else l -= d; }
  g /= p; l /= p;
  for (let i = p + 1; i < c.length; i++) { const d = c[i] - c[i - 1]; g = (g * (p - 1) + Math.max(d, 0)) / p; l = (l * (p - 1) + Math.max(-d, 0)) / p; }
  return l === 0 ? 100 : 100 - 100 / (1 + g / l);
}

const ema = (c, p) => { const k = 2 / (p + 1); let e = c[0]; return c.map((x, i) => (i === 0 ? e : (e = x * k + e * (1 - k)))); };

export function macd(c) {
  if (c.length < 35) return null;
  const f = ema(c, 12), s = ema(c, 26), m = f.map((x, i) => x - s[i]), sig = ema(m, 9);
  return { macd: m.at(-1), signal: sig.at(-1), hist: m.at(-1) - sig.at(-1) };
}

/** Compact rupee text: lakh crore, Cr, Lakh. Null/NaN -> "Not available". */
export function compactInr(v) {
  if (!Number.isFinite(v)) return "Not available";
  const a = Math.abs(v), s = v < 0 ? "-" : "";
  if (a >= 1e12) return `${s}₹${(a / 1e12).toFixed(2)} lakh crore`;
  if (a >= 1e7) return `${s}₹${(a / 1e7).toLocaleString("en-IN", { maximumFractionDigits: 2 })} Cr`;
  if (a >= 1e5) return `${s}₹${(a / 1e5).toFixed(2)} Lakh`;
  return `${s}₹${a.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
}

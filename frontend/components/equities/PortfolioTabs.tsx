"use client";

import React, { useEffect, useState } from "react";
import { compactInr, effectiveN, rebalance, sectorWeights, weightedMean, weightedPE, weights, whatIf } from "@/lib/equityCalc.mjs";
import { formatNumber } from "@/lib/terminal-format";

/* eslint-disable @typescript-eslint/no-explicit-any */
export type Row = any; // one row of rowsOf() in lib/equityCalc.mjs

export const card = "eq-card p-5";
const mute = "text-[#4B5A78] dark:text-[#AAB7D0]";
const up = "text-[#0A6B31] dark:text-[#6FDC9C]", down = "text-[#B3261E] dark:text-[#FF9A92]";
export const tone = (v?: number | null) => (v == null ? mute : v >= 0 ? up : down);
export const sgn = (v: number) => `${v >= 0 ? "+" : ""}${formatNumber(v, 2)}`;
const NA = "Not available";
const pc = (v: number | null | undefined, d = 2) => (v == null ? NA : `${formatNumber(v, d)}%`);
const inp = "rounded-lg border border-[#C9D3E6] dark:border-[#2B3644] bg-white dark:bg-[#171E2A] px-2.5 py-1.5 text-[13px]";
const th = `pb-2 pr-3 text-right text-[12px] font-semibold ${mute}`;

// ---- Parameters: which extra columns the holdings table shows, and the default sort. Kept in this browser. ----
export const PARAM_COLS = [
  { key: "sector", label: "Sector" }, { key: "pe", label: "P/E" }, { key: "pb", label: "P/B" }, { key: "roe", label: "ROE (%)" },
  { key: "dy", label: "Dividend yield (%)" }, { key: "beta", label: "Beta" },
] as const;
export type Params = { cols: string[]; sort: "weight" | "today" | "pnl" | "name" };
const PKEY = "fh.equities.params.v1", PDEF: Params = { cols: [], sort: "weight" };
export function useParams(): [Params, (p: Params) => void] {
  const [p, setP] = useState<Params>(PDEF);
  useEffect(() => { try { const j = JSON.parse(localStorage.getItem(PKEY) || "null"); if (j && Array.isArray(j.cols)) setP({ ...PDEF, ...j }); } catch { /* defaults */ } }, []);
  return [p, (n) => { setP(n); try { localStorage.setItem(PKEY, JSON.stringify(n)); } catch { /* private mode: not persisted */ } }];
}

function Bar({ pct, color }: { pct: number; color: string }) {
  return <div className="h-2 w-full rounded bg-[#E3EAF7] dark:bg-[#2B3644]"><div className="h-2 rounded" style={{ width: `${Math.min(100, Math.max(0, pct))}%`, background: color }} /></div>;
}

export function Allocation({ rows }: { rows: Row[] }) {
  const w = weights(rows, "invested"), sec = sectorWeights(rows, "invested");
  const maxPl = Math.max(1, ...rows.map((r: Row) => Math.abs(r.pnl ?? 0)));
  if (!rows.length) return <p className={`${card} ${mute}`}>No stocks in this portfolio yet.</p>;
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <section className={card}>
        <h3 className="mb-1 text-[15px] font-semibold">Allocation by stock</h3>
        <p className={`mb-3 text-[12px] ${mute}`}>Weights are on the invested amount (shares × buy price).</p>
        <ul className="space-y-2.5">
          {rows.map((r: Row, i: number) => (
            <li key={r.sym} className="text-[13px]">
              <div className="mb-1 flex justify-between"><span className="font-medium">{r.sym}</span><span className="tabular-nums">{pc(w[i])}</span></div>
              <Bar pct={w[i] ?? 0} color="#1A6FE8" />
            </li>
          ))}
        </ul>
      </section>
      <section className={card}>
        <h3 className="mb-3 text-[15px] font-semibold">Profit and loss by stock</h3>
        <ul className="space-y-2.5">
          {rows.map((r: Row) => (
            <li key={r.sym} className="text-[13px]">
              <div className="mb-1 flex justify-between"><span className="font-medium">{r.sym}</span>
                <span className={`tabular-nums ${tone(r.pnl)}`}>{r.pnl == null ? NA : sgn(r.pnl)}</span></div>
              <Bar pct={r.pnl == null ? 0 : (Math.abs(r.pnl) / maxPl) * 100} color={(r.pnl ?? 0) < 0 ? "#B3261E" : "#0A6B31"} />
            </li>
          ))}
        </ul>
      </section>
      <section className={`${card} lg:col-span-2`}>
        <h3 className="mb-1 text-[15px] font-semibold">Allocation by sector</h3>
        <p className={`mb-3 text-[12px] ${mute}`}>Invested-amount basis. Sector comes from Yahoo Finance; “{NA}” means it did not return one.</p>
        <ul className="grid gap-2.5 sm:grid-cols-2">
          {sec.map((s: { sector: string; weight: number }) => (
            <li key={s.sector} className="text-[13px]"><div className="mb-1 flex justify-between"><span>{s.sector}</span><span className="tabular-nums">{pc(s.weight)}</span></div><Bar pct={s.weight} color="#7A5AF8" /></li>
          ))}
        </ul>
      </section>
    </div>
  );
}

export function Analytics({ rows }: { rows: Row[] }) {
  const w = weights(rows, "value"), eff = effectiveN(w);
  const order = rows.map((r: Row, i: number) => ({ r, w: w[i] })).filter((x: { w: number | null }) => x.w != null).sort((a: { w: number }, b: { w: number }) => b.w - a.w);
  const top3 = order.slice(0, 3).reduce((a: number, x: { w: number }) => a + x.w, 0);
  const stat = (label: string, v: string, note?: string) => (
    <div className="rounded-xl border border-[#DCE4F3] dark:border-[#2B3644] p-3"><div className={`text-[12px] ${mute}`}>{label}</div><div className="mt-0.5 text-[18px] font-semibold tabular-nums">{v}</div>{note && <div className={`text-[11px] ${mute}`}>{note}</div>}</div>
  );
  const pe = weightedPE(rows), roe = weightedMean(rows, "roe"), pb = weightedMean(rows, "pb"), beta = weightedMean(rows, "beta");
  if (!order.length) return <p className={`${card} ${mute}`}>Analytics need shares and a live price for at least one stock.</p>;
  return (
    <div className="space-y-4">
      <p className={`text-[12px] ${mute}`}>Basis: <b>current value</b> (shares × live price), unlike Holdings and Allocation which use the invested amount.</p>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {stat("Effective number of stocks", eff == null ? NA : formatNumber(eff, 1), "1 ÷ Σ(weight²)")}
        {stat("Top 3 concentration", pc(top3, 1))}
        {stat("Largest position", `${order[0].r.sym} · ${pc(order[0].w, 1)}`)}
        {stat("Stocks priced", `${order.length} of ${rows.length}`)}
        {stat("Weighted P/E", pe == null ? NA : formatNumber(pe, 2), "positive P/E holdings only")}
        {stat("Weighted P/B", pb == null ? NA : formatNumber(pb, 2))}
        {stat("Weighted ROE", roe == null ? NA : pc(roe * 100), "value-weighted")}
        {stat("Weighted beta", beta == null ? NA : formatNumber(beta, 2))}
      </div>
      <section className={card}>
        <h3 className="mb-3 text-[15px] font-semibold">Positions by current value</h3>
        <ul className="space-y-2.5">{order.map((x: { r: Row; w: number }) => <li key={x.r.sym} className="text-[13px]"><div className="mb-1 flex justify-between"><span className="font-medium">{x.r.sym}</span><span className="tabular-nums">{pc(x.w)}</span></div><Bar pct={x.w} color="#1A6FE8" /></li>)}</ul>
      </section>
    </div>
  );
}

export function Parameters({ params, onChange }: { params: Params; onChange: (p: Params) => void }) {
  return (
    <section className={`${card} max-w-xl`}>
      <h3 className="mb-1 text-[15px] font-semibold">Holdings columns and sorting</h3>
      <p className={`mb-4 text-[12px] ${mute}`}>Saved in this browser. Extra columns come from Yahoo Finance; a value it does not return shows “{NA}”.</p>
      <fieldset className="grid grid-cols-2 gap-2">
        <legend className="sr-only">Extra columns</legend>
        {PARAM_COLS.map((c) => (
          <label key={c.key} className="flex items-center gap-2 text-[13px]">
            <input type="checkbox" checked={params.cols.includes(c.key)} onChange={(e) => onChange({ ...params, cols: e.target.checked ? [...params.cols, c.key] : params.cols.filter((k) => k !== c.key) })} />{c.label}
          </label>
        ))}
      </fieldset>
      <label className="mt-4 flex items-center gap-2 text-[13px]">Default sort
        <select className={inp} value={params.sort} onChange={(e) => onChange({ ...params, sort: e.target.value as Params["sort"] })}>
          <option value="weight">Weight</option><option value="today">Today</option><option value="pnl">Profit and loss</option><option value="name">Name</option>
        </select>
      </label>
    </section>
  );
}

export function Rebalance({ rows }: { rows: Row[] }) {
  const [mode, setMode] = useState<"equal" | "custom">("equal");
  const [t, setT] = useState<Record<string, string>>({});
  const held = rows.filter((r: Row) => r.qty != null);
  const targets = mode === "custom" ? Object.fromEntries(held.map((r: Row) => [r.sym, Number(t[r.sym]) || 0])) : null;
  const res = rebalance(rows, targets);
  const total = held.reduce((a: number, r: Row) => a + (Number(t[r.sym]) || 0), 0);
  return (
    <section className={card}>
      <h3 className="mb-1 text-[15px] font-semibold">Rebalance calculator</h3>
      <p className={`mb-3 text-[12px] ${mute}`}>Basis: <b>current value</b>. Whole shares: sells round up (never more than held), buys round down. Excludes fees, taxes and price impact. This places no orders.</p>
      <div className="mb-3 flex flex-wrap items-center gap-4 text-[13px]">
        <label className="flex items-center gap-1.5"><input type="radio" checked={mode === "equal"} onChange={() => setMode("equal")} />Equal weight</label>
        <label className="flex items-center gap-1.5"><input type="radio" checked={mode === "custom"} onChange={() => setMode("custom")} />Custom targets</label>
        {mode === "custom" && <span className={Math.abs(total - 100) > 0.1 ? down : up}>Targets total {formatNumber(total, 2)}%</span>}
      </div>
      {!res.ok && mode === "equal" && <p className={`text-[13px] ${mute}`}>{res.error}</p>}
      {mode === "custom" && !res.ok && <p role="alert" className={`mb-2 text-[13px] ${down}`}>{res.error}</p>}
      <div className="overflow-x-auto">
        <table className="w-full min-w-[640px] text-[13px]">
          <thead><tr><th className={`${th} text-left`}>Stock</th><th className={th}>Current weight</th><th className={th}>Target (%)</th><th className={th}>Action</th><th className={th}>Shares</th></tr></thead>
          <tbody>
            {held.map((r: Row) => {
              const l = res.lines.find((x: { sym: string }) => x.sym === r.sym);
              return (
                <tr key={r.sym} className="border-t border-[#E3EAF7] dark:border-[#2B3644]">
                  <td className="py-2 pr-3 font-medium">{r.sym}</td>
                  <td className="pr-3 text-right tabular-nums">{pc(l?.current)}</td>
                  <td className="pr-3 text-right">{mode === "custom" ? <input aria-label={`${r.sym} target`} inputMode="decimal" className={`${inp} w-20 text-right`} value={t[r.sym] ?? ""} onChange={(e) => setT({ ...t, [r.sym]: e.target.value })} /> : <span className="tabular-nums">{pc(l?.target)}</span>}</td>
                  <td className={`pr-3 text-right capitalize ${l?.side === "buy" ? up : l?.side === "sell" ? down : mute}`}>{l?.side ?? "—"}</td>
                  <td className="text-right tabular-nums">{l && l.side !== "none" ? Math.abs(l.shares) : l?.note ?? "—"}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {res.ok && <p className={`mt-3 text-[12px] ${mute}`}>Net cash needed (buys − sells): {compactInr(res.net)}</p>}
    </section>
  );
}

export function WhatIf({ rows }: { rows: Row[] }) {
  const [shock, setShock] = useState("-10");
  const [sector, setSector] = useState("");
  const [extra, setExtra] = useState("0");
  const sectors = Array.from(new Set(rows.map((r: Row) => r.sector).filter(Boolean))) as string[];
  const r = whatIf(rows, Number(shock) || 0, sector || null, Number(extra) || 0);
  return (
    <section className={card}>
      <h3 className="mb-1 text-[15px] font-semibold">What-if</h3>
      <p className={`mb-3 text-[12px] ${mute}`}>A straight-line price shock on current value, with an optional extra move for one sector. It is not a forecast.</p>
      <div className="mb-4 flex flex-wrap items-center gap-3 text-[13px]">
        <label className="flex items-center gap-1.5">All stocks move (%)<input aria-label="Market move percent" inputMode="decimal" className={`${inp} w-20 text-right`} value={shock} onChange={(e) => setShock(e.target.value)} /></label>
        <label className="flex items-center gap-1.5">Extra for sector
          <select className={inp} value={sector} onChange={(e) => setSector(e.target.value)}><option value="">None</option>{sectors.map((s) => <option key={s}>{s}</option>)}</select>
        </label>
        <label className="flex items-center gap-1.5">by (%)<input aria-label="Sector extra percent" inputMode="decimal" className={`${inp} w-20 text-right`} value={extra} onChange={(e) => setExtra(e.target.value)} disabled={!sector} /></label>
      </div>
      <div className="mb-3 grid grid-cols-3 gap-3 text-[13px]">
        <div><div className={mute}>Value now</div><div className="text-[17px] font-semibold tabular-nums">{compactInr(r.before)}</div></div>
        <div><div className={mute}>Value after</div><div className="text-[17px] font-semibold tabular-nums">{compactInr(r.after)}</div></div>
        <div><div className={mute}>Change</div><div className={`text-[17px] font-semibold tabular-nums ${tone(r.change)}`}>{r.changePct == null ? NA : `${sgn(r.change)} (${sgn(r.changePct)}%)`}</div></div>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[520px] text-[13px]">
          <thead><tr><th className={`${th} text-left`}>Stock</th><th className={th}>Move</th><th className={th}>Before</th><th className={th}>After</th></tr></thead>
          <tbody>{r.lines.map((l: { sym: string; move: number | null; before: number | null; after: number | null }) => (
            <tr key={l.sym} className="border-t border-[#E3EAF7] dark:border-[#2B3644]">
              <td className="py-2 pr-3 font-medium">{l.sym}</td><td className="pr-3 text-right tabular-nums">{l.move == null ? NA : `${sgn(l.move)}%`}</td>
              <td className="pr-3 text-right tabular-nums">{l.before == null ? NA : compactInr(l.before)}</td><td className="text-right tabular-nums">{l.after == null ? NA : compactInr(l.after)}</td>
            </tr>))}</tbody>
        </table>
      </div>
    </section>
  );
}

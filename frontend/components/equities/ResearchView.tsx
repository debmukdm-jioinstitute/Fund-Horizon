"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import EquitySearch from "@/components/backoffice/EquitySearch";
import {
  EquityAlert, EquityFund, EquityQuote, addEquityAlert, deleteEquityAlert, getEquityAlerts, getEquityFundamentals, getEquityQuotes,
  getEquityWatchlist, setEquityAlertActive, setEquityWatch,
} from "@/lib/backoffice";
import { compactInr } from "@/lib/equityCalc.mjs";
import { DEFAULT_PAGE_SIZE } from "@/lib/pagination";
import { formatNumber } from "@/lib/terminal-format";
import { useUrlState } from "@/lib/useUrlState";
import { card, sgn, tone } from "./PortfolioTabs";

const NA = "Not available";
const mute = "text-[#4B5A78] dark:text-[#AAB7D0]";
const inp = "rounded-lg border border-[#C9D3E6] dark:border-[#2B3644] bg-white dark:bg-[#171E2A] px-2.5 py-1.5 text-[13px]";
const btn = "rounded-full border border-[#C9D3E6] dark:border-[#2B3644] px-3 py-1.5 text-[12.5px] font-semibold hover:border-[#0B57D0] disabled:opacity-40";
const th = `pb-2 pr-3 text-right text-[12px] font-semibold ${mute} cursor-pointer select-none`;
const MAX_COMPARE = 4;
const TABS = [["overview", "Overview"], ["screener", "Screener"], ["compare", "Compare"], ["watch", "Watchlist & alerts"]] as const;
const n2 = (v?: number | null, d = 2) => (v == null ? NA : formatNumber(v, d));
const frac = (v?: number | null) => (v == null ? NA : `${formatNumber(v * 100, 2)}%`);

type Col = { key: keyof EquityFund; label: string; fmt: (f: EquityFund) => string };
const COLS: Col[] = [
  { key: "price", label: "Price (₹)", fmt: (f) => n2(f.price) }, { key: "market_cap", label: "Market cap", fmt: (f) => (f.market_cap == null ? NA : compactInr(f.market_cap)) },
  { key: "pe_trailing", label: "P/E", fmt: (f) => n2(f.pe_trailing) }, { key: "pe_forward", label: "Forward P/E", fmt: (f) => n2(f.pe_forward) },
  { key: "pb_ratio", label: "P/B", fmt: (f) => n2(f.pb_ratio) }, { key: "peg_ratio", label: "PEG", fmt: (f) => n2(f.peg_ratio) },
  { key: "roe", label: "ROE", fmt: (f) => frac(f.roe) }, { key: "profit_margin", label: "Net margin", fmt: (f) => frac(f.profit_margin) },
  { key: "debt_to_equity", label: "Debt to equity", fmt: (f) => n2(f.debt_to_equity) }, { key: "dividend_yield", label: "Dividend yield", fmt: (f) => frac(f.dividend_yield) },
  { key: "beta", label: "Beta", fmt: (f) => n2(f.beta) },
];

export default function ResearchView({ universe, onOpenStock }: { universe: string[]; onOpenStock: (sym: string) => void }) {
  const [tab, setTab] = useUrlState<string>("rtab", "overview", { push: true });
  const [watch, setWatch] = useState<string[]>([]);
  const [alerts, setAlerts] = useState<EquityAlert[]>([]);
  const [funds, setFunds] = useState<Record<string, EquityFund>>({});
  const [quotes, setQuotes] = useState<Record<string, EquityQuote>>({});
  const [cmp, setCmp] = useState<string[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const fail = (e: unknown) => setErr(e instanceof Error ? e.message : "Request failed");

  const reloadWA = useCallback(async () => { try { const [w, a] = await Promise.all([getEquityWatchlist(), getEquityAlerts()]); setWatch(w); setAlerts(a); } catch (e) { fail(e); } }, []);
  useEffect(() => { reloadWA(); }, [reloadWA]);

  // Everything we show lives in this set: your portfolios, your watchlist, what you are comparing.
  const syms = useMemo(() => Array.from(new Set([...universe, ...watch, ...cmp])).slice(0, 100), [universe, watch, cmp]);
  const key = syms.join(",");
  useEffect(() => {
    if (!key) return;
    const ac = new AbortController();
    setBusy(true);
    Promise.all([getEquityFundamentals(key.split(","), ac.signal), getEquityQuotes(key.split(","), ac.signal)])
      .then(([f, q]) => { setFunds(Object.fromEntries(f.map((x) => [x.symbol, x]))); setQuotes(Object.fromEntries(q.map((x) => [x.symbol, x]))); setErr(null); })
      .catch((e) => { if (!ac.signal.aborted) fail(e); })
      .finally(() => !ac.signal.aborted && setBusy(false));
    return () => ac.abort();
  }, [key]);

  const toggleWatch = async (s: string) => { try { await setEquityWatch(s, !watch.includes(s)); await reloadWA(); } catch (e) { fail(e); } };

  return (
    <div className="space-y-4">
      <div role="tablist" className="flex flex-wrap gap-5 border-b border-[#C9D3E6] dark:border-[#2B3644] text-[14px]">
        {TABS.map(([id, label]) => (
          <button key={id} role="tab" aria-selected={tab === id} onClick={() => setTab(id)}
            className={`-mb-px border-b-2 pb-2.5 font-semibold ${tab === id ? "border-[#0B57D0] text-[#0B57D0] dark:border-[#9DC1FF] dark:text-[#9DC1FF]" : `border-transparent ${mute}`}`}>{label}</button>
        ))}
      </div>
      {err && <p role="alert" className="text-sm text-[#B3261E]">{err}</p>}
      {tab === "overview" && <Overview syms={syms} quotes={quotes} watch={watch} busy={busy} onOpen={onOpenStock} />}
      {tab === "screener" && <Screener syms={syms} funds={funds} quotes={quotes} watch={watch} busy={busy} onOpen={onOpenStock} onWatch={toggleWatch} onCompare={(s) => setCmp((c) => (c.includes(s) || c.length >= MAX_COMPARE ? c : [...c, s]))} />}
      {tab === "compare" && <Compare cmp={cmp} funds={funds} onAdd={(s) => setCmp((c) => (c.includes(s) || c.length >= MAX_COMPARE ? c : [...c, s]))} onRemove={(s) => setCmp((c) => c.filter((x) => x !== s))} onOpen={onOpenStock} />}
      {tab === "watch" && <WatchAlerts watch={watch} alerts={alerts} quotes={quotes} onOpen={onOpenStock} onWatch={toggleWatch} reload={reloadWA} fail={fail} />}
    </div>
  );
}

function Overview({ syms, quotes, watch, busy, onOpen }: { syms: string[]; quotes: Record<string, EquityQuote>; watch: string[]; busy: boolean; onOpen: (s: string) => void }) {
  const list = syms.map((s) => quotes[s]).filter((q) => q?.change_pct != null).sort((a, b) => (b.change_pct ?? 0) - (a.change_pct ?? 0));
  const Mv = ({ q }: { q: EquityQuote }) => (
    <li className="flex items-center justify-between border-b border-[#E3EAF7] dark:border-[#2B3644] py-2 text-[13px]">
      <button className="text-left font-semibold text-[#0B57D0] dark:text-[#9DC1FF] hover:underline" onClick={() => onOpen(q.symbol)}>{q.name ?? q.symbol} <span className={`text-[11px] font-normal ${mute}`}>{q.symbol}</span></button>
      <span className={`tabular-nums ${tone(q.change_pct)}`}>{sgn(q.change_pct ?? 0)}%</span>
    </li>
  );
  return (
    <div className="space-y-4">
      <section className={card}>
        <label htmlFor="research-search" className={`mb-1.5 block text-[12px] font-semibold ${mute}`}>Research any NSE stock</label>
        <div className="relative max-w-xl"><EquitySearch id="research-search" pickLabel="Research ↗" onPick={(x) => onOpen(x.symbol)} /></div>
      </section>
      <div className="grid gap-4 md:grid-cols-2">
        <section className={card}><h3 className="mb-1 text-[14px] font-semibold">Top gainers today</h3><ul>{list.filter((q) => (q.change_pct ?? 0) > 0).slice(0, 5).map((q) => <Mv key={q.symbol} q={q} />)}</ul>
          {!list.some((q) => (q.change_pct ?? 0) > 0) && <p className={`text-[13px] ${mute}`}>{busy ? "Loading…" : "None in your stocks."}</p>}</section>
        <section className={card}><h3 className="mb-1 text-[14px] font-semibold">Top losers today</h3><ul>{[...list].reverse().filter((q) => (q.change_pct ?? 0) < 0).slice(0, 5).map((q) => <Mv key={q.symbol} q={q} />)}</ul>
          {!list.some((q) => (q.change_pct ?? 0) < 0) && <p className={`text-[13px] ${mute}`}>{busy ? "Loading…" : "None in your stocks."}</p>}</section>
      </div>
      <p className={`text-[12px] ${mute}`}>Covers the {syms.length} stocks in your portfolios and watchlist ({watch.length} watched). Yahoo Finance, unofficial, may lag about 15 minutes.</p>
    </div>
  );
}

function Screener({ syms, funds, quotes, watch, busy, onOpen, onWatch, onCompare }: { syms: string[]; funds: Record<string, EquityFund>; quotes: Record<string, EquityQuote>; watch: string[]; busy: boolean; onOpen: (s: string) => void; onWatch: (s: string) => void; onCompare: (s: string) => void }) {
  const [q, setQ] = useState(""), [sector, setSector] = useState(""), [maxPe, setMaxPe] = useState(""), [minRoe, setMinRoe] = useState("");
  const [sort, setSort] = useState<keyof EquityFund>("market_cap"), [desc, setDesc] = useState(true);
  const [size, setSize] = useState(DEFAULT_PAGE_SIZE);
  const rows = syms.map((s) => ({ ...(funds[s] ?? { symbol: s }), price: quotes[s]?.price ?? funds[s]?.price })) as EquityFund[];
  const sectors = Array.from(new Set(rows.map((r) => r.sector).filter(Boolean))) as string[];
  const shown = rows
    .filter((r) => (!q || `${r.symbol} ${r.name ?? ""}`.toLowerCase().includes(q.toLowerCase())) && (!sector || r.sector === sector)
      && (!maxPe || (r.pe_trailing != null && r.pe_trailing > 0 && r.pe_trailing <= Number(maxPe))) && (!minRoe || (r.roe != null && r.roe * 100 >= Number(minRoe))))
    .sort((a, b) => { const x = a[sort] as number | null, y = b[sort] as number | null; if (x == null) return 1; if (y == null) return -1; return desc ? y - x : x - y; })
    .slice(0, size || undefined);
  const head = (c: Col) => <th key={c.key} className={th} onClick={() => (sort === c.key ? setDesc(!desc) : (setSort(c.key), setDesc(true)))} aria-sort={sort === c.key ? (desc ? "descending" : "ascending") : "none"}>{c.label}{sort === c.key ? (desc ? " ↓" : " ↑") : ""}</th>;
  return (
    <section className={card}>
      <p className={`mb-3 text-[12px] ${mute}`}>Screens the {syms.length} stocks in your portfolios and watchlist, not the whole market. Ratios from Yahoo Finance; blanks mean it returned none.</p>
      <div className="mb-3 flex flex-wrap items-center gap-3 text-[13px]">
        <input aria-label="Filter stocks" placeholder="Filter by name or symbol" className={`${inp} w-52`} value={q} onChange={(e) => setQ(e.target.value)} />
        <select aria-label="Sector" className={inp} value={sector} onChange={(e) => setSector(e.target.value)}><option value="">All sectors</option>{sectors.map((s) => <option key={s}>{s}</option>)}</select>
        <label className="flex items-center gap-1.5">P/E up to<input inputMode="decimal" className={`${inp} w-16 text-right`} value={maxPe} onChange={(e) => setMaxPe(e.target.value)} /></label>
        <label className="flex items-center gap-1.5">ROE at least (%)<input inputMode="decimal" className={`${inp} w-16 text-right`} value={minRoe} onChange={(e) => setMinRoe(e.target.value)} /></label>
        <label className="ml-auto flex items-center gap-1.5">Rows<select className={inp} value={size} onChange={(e) => setSize(Number(e.target.value))}>{[10, 25, 50, DEFAULT_PAGE_SIZE, 0].map((v) => <option key={v} value={v}>{v === 0 ? "All" : v}</option>)}</select></label>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[980px] text-[13px]">
          <thead><tr><th className={`${th} text-left`}>Stock</th><th className={`${th} text-left`}>Sector</th>{COLS.map(head)}<th /></tr></thead>
          <tbody>
            {shown.map((r) => (
              <tr key={r.symbol} className="border-t border-[#E3EAF7] dark:border-[#2B3644]">
                <td className="py-2 pr-3"><button className="text-left font-semibold text-[#0B57D0] dark:text-[#9DC1FF] hover:underline" onClick={() => onOpen(r.symbol)}>{r.name ?? r.symbol}</button><div className={`text-[11px] ${mute}`}>{r.symbol}{r.error ? " · no data" : ""}</div></td>
                <td className="pr-3">{r.sector ?? NA}</td>
                {COLS.map((c) => <td key={c.key} className="pr-3 text-right tabular-nums">{c.fmt(r)}</td>)}
                <td className="whitespace-nowrap text-right"><button className={btn} onClick={() => onWatch(r.symbol)}>{watch.includes(r.symbol) ? "Unwatch" : "Watch"}</button> <button className={btn} onClick={() => onCompare(r.symbol)}>Compare</button></td>
              </tr>
            ))}
            {!shown.length && <tr><td colSpan={COLS.length + 3} className={`py-6 text-center ${mute}`}>{busy ? "Loading…" : "No stock matches."}</td></tr>}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function Compare({ cmp, funds, onAdd, onRemove, onOpen }: { cmp: string[]; funds: Record<string, EquityFund>; onAdd: (s: string) => void; onRemove: (s: string) => void; onOpen: (s: string) => void }) {
  return (
    <section className={card}>
      <div className="mb-3 flex flex-wrap items-center gap-3">
        <div className="relative w-72"><EquitySearch id="compare-search" pickLabel="+ Compare" isAdded={(s) => cmp.includes(s)} onPick={(x) => onAdd(x.symbol)} /></div>
        <span className={`text-[12px] ${mute}`}>{cmp.length} of {MAX_COMPARE} stocks{cmp.length >= MAX_COMPARE ? " (limit reached)" : ""}</span>
      </div>
      {!cmp.length ? <p className={`text-[13px] ${mute}`}>Search for up to {MAX_COMPARE} stocks, or press Compare on a stock in the Screener.</p> : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[560px] text-[13px]">
            <thead><tr><th className={`${th} text-left`}>Metric</th>{cmp.map((s) => <th key={s} className="pb-2 pr-3 text-right"><button className="font-semibold text-[#0B57D0] dark:text-[#9DC1FF] hover:underline" onClick={() => onOpen(s)}>{s}</button> <button aria-label={`Remove ${s}`} className={mute} onClick={() => onRemove(s)}>×</button></th>)}</tr></thead>
            <tbody>
              <tr className="border-t border-[#E3EAF7] dark:border-[#2B3644]"><td className="py-2 pr-3">Sector</td>{cmp.map((s) => <td key={s} className="pr-3 text-right">{funds[s]?.sector ?? NA}</td>)}</tr>
              {COLS.map((c) => <tr key={c.key} className="border-t border-[#E3EAF7] dark:border-[#2B3644]"><td className="py-2 pr-3">{c.label}</td>{cmp.map((s) => <td key={s} className="pr-3 text-right tabular-nums">{funds[s] && !funds[s].error ? c.fmt(funds[s]) : NA}</td>)}</tr>)}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

function WatchAlerts({ watch, alerts, quotes, onOpen, onWatch, reload, fail }: { watch: string[]; alerts: EquityAlert[]; quotes: Record<string, EquityQuote>; onOpen: (s: string) => void; onWatch: (s: string) => void; reload: () => Promise<void>; fail: (e: unknown) => void }) {
  const [sym, setSym] = useState(""), [dir, setDir] = useState<"above" | "below">("above"), [price, setPrice] = useState("");
  const run = async (f: () => Promise<unknown>) => { try { await f(); await reload(); } catch (e) { fail(e); } };
  const create = () => { const p = Number(price), s = sym.trim().toUpperCase(); if (!s || !(p > 0)) return fail(new Error("Enter a symbol and a price above zero.")); run(async () => { await addEquityAlert(s, dir, p); setSym(""); setPrice(""); }); };
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <section className={card}>
        <h3 className="mb-2 text-[15px] font-semibold">Watchlist</h3>
        <div className="relative mb-3"><EquitySearch id="watch-search" pickLabel="+ Watch" isAdded={(s) => watch.includes(s)} onPick={(x) => onWatch(x.symbol)} /></div>
        <ul>{watch.map((s) => (
          <li key={s} className="flex items-center justify-between border-b border-[#E3EAF7] dark:border-[#2B3644] py-2 text-[13px]">
            <button className="font-semibold text-[#0B57D0] dark:text-[#9DC1FF] hover:underline" onClick={() => onOpen(s)}>{s}</button>
            <span className="flex items-center gap-3"><span className={`tabular-nums ${tone(quotes[s]?.change_pct)}`}>{quotes[s]?.price != null ? `${formatNumber(quotes[s].price!, 2)} (${sgn(quotes[s].change_pct ?? 0)}%)` : NA}</span><button className={btn} onClick={() => onWatch(s)}>Remove</button></span>
          </li>))}</ul>
        {!watch.length && <p className={`text-[13px] ${mute}`}>Nothing watched yet.</p>}
      </section>
      <section className={card}>
        <h3 className="mb-1 text-[15px] font-semibold">Price alerts</h3>
        <p className={`mb-3 text-[12px] ${mute}`}>Alerts show here when a price is hit. Nothing is emailed or pushed.</p>
        <div className="mb-3 flex flex-wrap items-center gap-2 text-[13px]">
          <input aria-label="Alert symbol" placeholder="Symbol" className={`${inp} w-28 uppercase`} value={sym} onChange={(e) => setSym(e.target.value)} />
          <select aria-label="Alert direction" className={inp} value={dir} onChange={(e) => setDir(e.target.value as "above" | "below")}><option value="above">goes above</option><option value="below">falls below</option></select>
          <input aria-label="Alert price" inputMode="decimal" placeholder="Price" className={`${inp} w-24 text-right`} value={price} onChange={(e) => setPrice(e.target.value)} />
          <button className={btn} onClick={create}>Add alert</button>
        </div>
        <ul>{alerts.map((a) => (
          <li key={a.id} className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E3EAF7] dark:border-[#2B3644] py-2 text-[13px]">
            <span><button className="font-semibold text-[#0B57D0] dark:text-[#9DC1FF] hover:underline" onClick={() => onOpen(a.symbol)}>{a.symbol}</button> {a.direction} ₹{formatNumber(a.price, 2)}
              <span className={`ml-2 text-[11px] ${mute}`}>last {a.last_price == null ? NA : formatNumber(a.last_price, 2)}</span>
              {a.triggered && <span className="ml-2 rounded-full bg-[#FCE7E5] px-2 py-0.5 text-[11px] font-semibold text-[#B3261E]">Triggered</span>}
              {!a.active && <span className={`ml-2 text-[11px] ${mute}`}>paused</span>}</span>
            <span className="flex gap-2"><button className={btn} onClick={() => run(() => setEquityAlertActive(a.id, !a.active))}>{a.active ? "Pause" : "Resume"}</button><button className={btn} onClick={() => run(() => deleteEquityAlert(a.id))}>Delete</button></span>
          </li>))}</ul>
        {!alerts.length && <p className={`text-[13px] ${mute}`}>No alerts yet.</p>}
      </section>
    </div>
  );
}

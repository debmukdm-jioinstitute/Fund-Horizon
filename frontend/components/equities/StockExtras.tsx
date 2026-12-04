"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  EquityNote, addEquityAlert, addEquityNote, deleteEquityNote, getEquityChart, getEquityNotes, getEquityWatchlist, setEquityWatch,
} from "@/lib/backoffice";
import { macd, rsi, sma } from "@/lib/equityCalc.mjs";
import { formatISTDateTime, formatNumber } from "@/lib/terminal-format";

const NA = "Not available";
const btn = "rounded border border-[#D5D9DD] dark:border-[#2B3644] bg-white dark:bg-[#171E2A] px-3 py-1.5 text-sm hover:border-[#0B57D0] disabled:opacity-40";
const inp = "rounded border border-[#D5D9DD] dark:border-[#2B3644] bg-white dark:bg-[#171E2A] px-2 py-1.5 text-sm";
const n2 = (v: number | null) => (v == null ? NA : formatNumber(v, 2));

/** Watch toggle + price alert for one stock. Alerts are shown in-app only; nothing is emailed or pushed. */
export function StockActions({ symbol, price }: { symbol: string; price?: number | null }) {
  const [watched, setWatched] = useState(false);
  const [open, setOpen] = useState(false);
  const [dir, setDir] = useState<"above" | "below">("above");
  const [px, setPx] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  useEffect(() => { getEquityWatchlist().then((w) => setWatched(w.includes(symbol))).catch(() => {}); }, [symbol]);
  const say = (m: string) => { setMsg(m); setTimeout(() => setMsg(null), 3000); };
  const toggle = async () => { try { await setEquityWatch(symbol, !watched); setWatched(!watched); } catch (e) { say(e instanceof Error ? e.message : "Failed"); } };
  const create = async () => {
    const p = Number(px);
    if (!(p > 0)) return say("Enter a price above zero.");
    try { await addEquityAlert(symbol, dir, p); setOpen(false); setPx(""); say(`Alert set: ${symbol} ${dir} ₹${formatNumber(p, 2)}. Shown in Research > Watchlist & alerts.`); } catch (e) { say(e instanceof Error ? e.message : "Failed"); }
  };
  return (
    <div className="flex flex-wrap items-center gap-2">
      <button className={btn} onClick={toggle} aria-pressed={watched}>{watched ? "★ Watching" : "☆ Watch"}</button>
      <button className={btn} onClick={() => { setOpen(!open); if (!px && price) setPx(String(price)); }}>Set alert</button>
      {open && (
        <span className="flex items-center gap-1.5">
          <select aria-label="Alert direction" className={inp} value={dir} onChange={(e) => setDir(e.target.value as "above" | "below")}><option value="above">goes above</option><option value="below">falls below</option></select>
          <input aria-label="Alert price" inputMode="decimal" className={`${inp} w-24 text-right`} value={px} onChange={(e) => setPx(e.target.value)} />
          <button className={btn} onClick={create}>Save</button>
        </span>
      )}
      {msg && <span role="status" className="text-sm text-[#4B5A78] dark:text-[#AAB7D0]">{msg}</span>}
    </div>
  );
}

/** Moving averages, RSI and MACD from one year of daily closes. Rule-based readings, not a recommendation. */
export function Technicals({ symbol }: { symbol: string }) {
  const [closes, setCloses] = useState<number[] | null>(null);
  const [err, setErr] = useState(false);
  useEffect(() => {
    const ac = new AbortController();
    setCloses(null); setErr(false);
    getEquityChart(symbol, "1y", ac.signal).then((d) => setCloses(d.candles.map((c) => c.close).filter(Number.isFinite))).catch(() => !ac.signal.aborted && setErr(true));
    return () => ac.abort();
  }, [symbol]);
  if (err) return <p className="text-sm text-[#B3261E]">Price history is unavailable right now.</p>;
  if (!closes) return <p className="text-sm text-[#4B5A78] dark:text-[#AAB7D0]">Loading price history…</p>;
  const last = closes.at(-1) ?? null, s20 = sma(closes, 20), s50 = sma(closes, 50), s200 = sma(closes, 200), r = rsi(closes), m = macd(closes);
  const rel = (a: number | null, b: number | null) => (a == null || b == null ? NA : a > b ? "Above" : "Below");
  const rows: [string, string, string][] = [
    ["Last close (₹)", n2(last), `${closes.length} daily closes used`],
    ["SMA 20", n2(s20), `Price is ${rel(last, s20).toLowerCase()}`], ["SMA 50", n2(s50), `Price is ${rel(last, s50).toLowerCase()}`], ["SMA 200", n2(s200), s200 == null ? "Needs 200 days of history" : `Price is ${rel(last, s200).toLowerCase()}`],
    ["RSI (14)", n2(r), r == null ? NA : r >= 70 ? "Overbought zone (70 or more)" : r <= 30 ? "Oversold zone (30 or less)" : "Neutral zone"],
    ["MACD", m ? n2(m.macd) : NA, m ? `Signal ${n2(m.signal)}, histogram ${n2(m.hist)} (${m.hist >= 0 ? "above" : "below"} signal)` : "Needs 35 days of history"],
  ];
  return (
    <div className="rounded border border-[#E8EBED] dark:border-[#2B3644] p-5">
      <table className="w-full text-sm"><tbody>
        {rows.map(([k, v, note]) => <tr key={k} className="border-b border-[#E8EBED] dark:border-[#2B3644] last:border-0"><td className="py-2.5 pr-4 text-[#4B5A78] dark:text-[#AAB7D0]">{k}</td><td className="pr-4 text-right font-medium tabular-nums">{v}</td><td className="text-[#4B5A78] dark:text-[#AAB7D0]">{note}</td></tr>)}
      </tbody></table>
      <p className="mt-3 text-xs text-[#4B5A78] dark:text-[#AAB7D0]">Calculated here from Yahoo Finance daily closes. Descriptive readings, not advice. Composite scores are not available.</p>
    </div>
  );
}

export function Notes({ symbol }: { symbol: string }) {
  const [notes, setNotes] = useState<EquityNote[]>([]);
  const [text, setText] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const load = useCallback(() => getEquityNotes(symbol).then(setNotes).catch((e) => setErr(e instanceof Error ? e.message : "Failed")), [symbol]);
  useEffect(() => { load(); }, [load]);
  const add = async () => { if (!text.trim()) return; try { await addEquityNote(symbol, text); setText(""); setErr(null); await load(); } catch (e) { setErr(e instanceof Error ? e.message : "Failed"); } };
  return (
    <section className="rounded border border-[#E8EBED] dark:border-[#2B3644] p-5">
      <h3 className="mb-2 text-sm font-semibold">Your notes on {symbol}</h3>
      <p className="mb-2 text-xs text-[#4B5A78] dark:text-[#AAB7D0]">Private to you.</p>
      <div className="mb-3 flex gap-2"><textarea aria-label="New note" rows={2} maxLength={4000} className={`${inp} flex-1`} value={text} onChange={(e) => setText(e.target.value)} /><button className={btn} onClick={add}>Add note</button></div>
      {err && <p role="alert" className="mb-2 text-sm text-[#B3261E]">{err}</p>}
      <ul className="space-y-2">{notes.map((n) => (
        <li key={n.id} className="flex items-start justify-between gap-3 border-b border-[#E8EBED] dark:border-[#2B3644] pb-2 text-sm">
          <span><span className="whitespace-pre-wrap">{n.text}</span><span className="block text-xs text-[#4B5A78] dark:text-[#AAB7D0]">{formatISTDateTime(n.created_at)}</span></span>
          <button className="text-xs text-[#B3261E]" onClick={async () => { await deleteEquityNote(n.id).catch(() => {}); load(); }}>Delete</button>
        </li>))}</ul>
      {!notes.length && <p className="text-sm text-[#4B5A78] dark:text-[#AAB7D0]">No notes yet.</p>}
    </section>
  );
}

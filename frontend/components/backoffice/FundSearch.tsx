"use client";

import React, { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { apiGet } from "@/lib/apiGet";
import { AmcLogo } from "@/components/BrandLogo";
import { useAnchor } from "@/lib/useAnchor";

export interface FundHit { code: string; name: string; cat: string; amc: string; plan: string; aum: number | null; ter: number | null; r1: number | null; r3: number | null; score: number | null }
interface Row { code: string; name: string; cat_label?: string; amc?: string; plan?: string; aum_cr?: number | null; ter?: number | null; ret_1y?: number | null; cagr_3y?: number | null; fh_score?: number | null }

const CACHE = new Map<string, FundHit[]>();  // per tab; the server frame refreshes every 5 min, so a stale hit list is harmless
const hint ="text-[11.5px] text-[#667085] dark:text-[#9AA3B2]";
const cols = "sm:grid-cols-[minmax(0,1fr)_92px_64px_72px_72px_56px]";
const pct = (v: number | null) => (v == null ? "-" : `${v.toFixed(2)}%`);
const tone = (v: number | null) => (v == null ? "" : v < 0 ? "text-[#B42318] dark:text-[#FDA29B]" : "text-[#067647] dark:text-[#75E1A0]");
const aumText = (v: number | null) => (v == null ? "-" : `₹${Math.round(v).toLocaleString("en-IN")} Cr`);

/**
 * Type-ahead over the mutual fund screener, shown as a "Matching funds" table: logo, name, plan, category, AUM, TER, 1Y and 3Y return, FH score.
 * Single pick by default (click a row). Pass `onUnpick` for multi-select: rows get checkboxes, the list stays open, and the footer shows the count (`selected` / `max`).
 */
export default function FundSearch({ onPick, onUnpick, onClear, selected = [], exclude, max, plan, placeholder, id = "fund-search" }:
  { onPick: (h: FundHit) => void; onUnpick?: (code: string) => void; onClear?: () => void; selected?: string[]; exclude?: string[]; max?: number; plan?: string; placeholder?: string; id?: string }) {
  const [q, setQ] = useState("");
  const [hits, setHits] = useState<FundHit[]>([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [busy, setBusy] = useState(false);
  const seq = useRef(0);
  const multi = !!onUnpick;
  const chosen = exclude ?? selected;
  const full = max != null && chosen.length >= max;

  useEffect(() => {
    const term = q.trim();
    if (term.length < 2) { setHits([]); setBusy(false); return; }
    const n = ++seq.current;
    const p = new URLSearchParams({ q: term, limit: "10" });
    if (plan) p.set("plan", plan);
    const url = `/api/backoffice/mutual-funds/search?${p}`;
    const cached = CACHE.get(url);
    if (cached) { setHits(cached); setActive(0); setBusy(false); return; }  // repeat query: instant
    setBusy(true);
    const t = setTimeout(() => {  // 60 ms: skips keystrokes typed faster than a fast typist, then one tiny request
      apiGet<{ data: Row[] }>(url)
        .then((d) => {
          const h = d.data.map((r) => ({ code: r.code, name: r.name, cat: r.cat_label ?? "", amc: r.amc ?? "", plan: r.plan ?? "", aum: r.aum_cr ?? null, ter: r.ter ?? null, r1: r.ret_1y ?? null, r3: r.cagr_3y ?? null, score: r.fh_score ?? null }));
          if (CACHE.size > 200) CACHE.clear();
          CACHE.set(url, h);
          if (n === seq.current) { setHits(h); setActive(0); }
        })
        .catch(() => { if (n === seq.current) setHits([]); })
        .finally(() => { if (n === seq.current) setBusy(false); });
    }, 60);
    return () => clearTimeout(t);
  }, [q, plan]);

  const show = open && q.trim().length >= 2;
  const { ref: box, style: pos } = useAnchor<HTMLDivElement>(show);
  const pick = (h: FundHit) => {
    if (!multi) { setQ(""); setHits([]); setOpen(false); onPick(h); return; }
    if (chosen.includes(h.code)) onUnpick!(h.code); else if (!full) onPick(h);
  };
  const reset = () => { setQ(""); setHits([]); setOpen(false); };
  const dash = (v: number | null, f: (n: number) => string) => (v == null ? "—" : f(v));
  return (
    <div>
      <div ref={box} className="flex items-center gap-2 rounded-xl border border-[#D0D5DD] dark:border-[#2B3644] bg-white dark:bg-[#171E2A] px-3 py-2 focus-within:border-[#006F64]">
        <svg aria-hidden width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"><circle cx="9" cy="9" r="6" /><path d="m14 14 4 4" /></svg>
        <input className="min-w-0 flex-1 bg-transparent text-[14px] outline-none" role="combobox" aria-expanded={open} aria-controls={id} autoComplete="off" value={q}
          placeholder={placeholder ?? "Type a fund name or scheme code"} onChange={(e) => { setQ(e.target.value); setOpen(true); }} onFocus={() => setOpen(true)} onBlur={() => setOpen(false)}
          onKeyDown={(e) => {
            if (e.key === "ArrowDown") { e.preventDefault(); setActive((a) => Math.min(a + 1, hits.length - 1)); }
            else if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => Math.max(a - 1, 0)); }
            else if (e.key === "Enter" && hits[active]) { e.preventDefault(); pick(hits[active]); }
            else if (e.key === "Escape") setOpen(false);
          }} />
        {q && <kbd className="hidden rounded border border-[#D0D5DD] dark:border-[#2B3644] px-1.5 py-0.5 text-[10.5px] text-[#667085] sm:inline">esc</kbd>}
        {q && <button type="button" aria-label="Clear search" className="px-1 text-[16px] leading-none text-[#667085]" onMouseDown={(e) => { e.preventDefault(); reset(); }}>×</button>}
      </div>
      {show && pos && createPortal(
        <div id={id} role="listbox" aria-multiselectable={multi} onMouseDown={(e) => e.preventDefault()} style={pos}
          className="z-[100] overflow-hidden rounded-xl border border-[#E4E9EF] dark:border-[#2B3644] bg-white dark:bg-[#171E2A] shadow-xl">
          <div className="flex items-center justify-between gap-2 px-4 pt-3 text-[13px]"><b>Matching funds</b><span className={hint}>{multi ? "Choose a fund to add to your selection" : "Choose a fund"}</span></div>
          <div className={`hidden gap-3 px-4 pb-1 pt-3 text-[10.5px] font-semibold uppercase tracking-wide text-[#667085] sm:grid ${cols}`}>
            <span>Fund</span><span className="text-right">AUM</span><span className="text-right">TER</span><span className="text-right">1Y return</span><span className="text-right">3Y return</span><span className="text-right">FH score</span>
          </div>
          <ul className="max-h-[min(22rem,55vh)] overflow-auto px-2 pb-2">
            {hits.map((h, i) => {
              const on = chosen.includes(h.code);
              const blocked = multi && !on && full;
              return (
                <li key={h.code} role="option" aria-selected={on} aria-disabled={blocked} onMouseEnter={() => setActive(i)} onMouseDown={(e) => { e.preventDefault(); pick(h); }}
                  className={`grid cursor-pointer items-center gap-x-3 gap-y-1 rounded-lg px-2 py-2.5 ${cols} ${on ? "bg-[#F2F4F7] dark:bg-[#1B2433]" : i === active ? "bg-[#F9FAFB] dark:bg-[#1B2433]/60" : ""} ${blocked || (on && !multi) ? "opacity-50" : ""}`}>
                  <div className="flex min-w-0 items-center gap-3">
                    {multi && <span aria-hidden className={`grid h-[18px] w-[18px] shrink-0 place-items-center rounded border text-[12px] leading-none text-white ${on ? "border-[#12B76A] bg-[#12B76A]" : "border-[#D0D5DD] dark:border-[#475467]"}`}>{on ? "✓" : ""}</span>}
                    {h.amc ? <AmcLogo amc={h.amc} className="h-9 min-w-9 max-w-[3.5rem] shrink-0 text-[9px]" /> : null}
                    <div className="min-w-0">
                      <div className="truncate text-[14px] font-semibold">{h.name}</div>
                      <div className={`${hint} truncate`}>{h.plan} plan · {h.code}{on && !multi ? " · already added" : ""}</div>
                      <div className={`${hint} truncate`}>{h.cat} · {h.amc}</div>
                    </div>
                  </div>
                  <div className={`${hint} col-span-full flex flex-wrap gap-x-3 sm:hidden`}>
                    <span>AUM {dash(h.aum, aumText as (n: number) => string)}</span><span>TER {dash(h.ter, (n) => `${n.toFixed(2)}%`)}</span><span>1Y {dash(h.r1, (n) => pct(n))}</span><span>3Y {dash(h.r3, (n) => pct(n))}</span><span>FH score {dash(h.score, (n) => n.toFixed(0))}</span>
                  </div>
                  <span className="hidden text-right text-[13px] tabular-nums sm:block">{dash(h.aum, aumText as (n: number) => string)}</span>
                  <span className="hidden text-right text-[13px] tabular-nums sm:block">{dash(h.ter, (n) => `${n.toFixed(2)}%`)}</span>
                  <b className={`hidden text-right text-[13px] tabular-nums sm:block ${tone(h.r1)}`}>{dash(h.r1, (n) => pct(n))}</b>
                  <b className={`hidden text-right text-[13px] tabular-nums sm:block ${tone(h.r3)}`}>{dash(h.r3, (n) => pct(n))}</b>
                  <span className="hidden text-right text-[13px] tabular-nums sm:block">{dash(h.score, (n) => n.toFixed(0))}</span>
                </li>
              );
            })}
            {!hits.length && <li className={`px-3 py-3 ${hint}`}>{busy ? "Searching…" : "No fund found. Check the spelling or try the scheme code."}</li>}
          </ul>
          {multi && (
            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#E4E9EF] dark:border-[#2B3644] px-4 py-3 text-[13px]">
              <div className="min-w-[10rem]">
                <div>{chosen.length}{max != null ? ` of ${max}` : ""} fund{chosen.length === 1 ? "" : "s"} selected</div>
                {max != null && <div className="mt-1 h-[3px] rounded bg-[#D0D5DD] dark:bg-[#2B3644]"><div className="h-full rounded bg-[#12B76A]" style={{ width: `${Math.min(100, (chosen.length / max) * 100)}%` }} /></div>}
              </div>
              <div className="flex items-center gap-3">
                {onClear && <button type="button" className="text-[#344054] dark:text-[#D0D5DD]" disabled={!chosen.length} onMouseDown={(e) => { e.preventDefault(); onClear(); }}>Clear selection</button>}
                <button type="button" className="rounded-lg bg-[#101828] px-4 py-2 font-semibold text-white dark:bg-white dark:text-[#101828]" onMouseDown={(e) => { e.preventDefault(); reset(); }}>Done</button>
              </div>
            </div>
          )}
        </div>, document.body)}
    </div>
  );
}

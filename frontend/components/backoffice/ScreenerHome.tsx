"use client";

import React, { useState } from "react";
import { MfScreenerGroup } from "@/lib/backoffice";
import { formatISTDate } from "@/lib/terminal-format";

export interface HomeView { key: string; title: string; text: string; tag: string; href: string }

interface Props {
  views: HomeView[];
  total: number;
  loading: boolean;
  asOf?: string | null;
  groups: MfScreenerGroup[];
  category: string[];
  setCategory: (c: string[]) => void;
  planValue: string;
  setPlan: (p: string[]) => void;
  recCount: number;
  recommended: boolean;
  toggleRec: () => void;
  nextWave: boolean;
  toggleNextWave: () => void;
  custom: boolean;
  toggleCustom: () => void;
  query: string;
  setQuery: (q: string) => void;
  onSearch: () => void;
  onUpload: () => void;
  onAllFilters: () => void;
  onReset: () => void;
}

const LIME = "#D4F55A";
const INK = "#0E110D";
const label = "font-mono text-[11px] uppercase tracking-[0.08em] text-[#7A7F76]";
const box = "block w-full border border-[#1F2A1B] bg-[#0E110D] px-4 py-4 text-left text-[16px] text-[#EDF2E6]";
const tag = "font-mono text-[10px] uppercase tracking-[0.08em]";

/** Dark "choose your perspective" home of the mutual fund screener: filter rail plus one card per view. */
export default function ScreenerHome(p: Props) {
  const [edit, setEdit] = useState(false);
  const [group, setGroup] = useState("Equity");
  const all = p.groups.flatMap((g) => g.categories);
  const picked = all.filter((c) => p.category.includes(c.key));
  const toggle = (k: string) => p.setCategory(p.category.includes(k) ? p.category.filter((x) => x !== k) : [...p.category, k]);
  const [first, ...rest] = p.views;
  const names = picked.map((c) => c.label).join(" & ") || "All categories";
  const quick = (on: boolean) => `${box} ${on ? "!border-[#D4F55A] !text-[#D4F55A]" : ""}`;

  return (
    <div className="-mx-4 -my-4 bg-white text-[#0E110D] sm:-mx-6">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#E3E6DF] px-4 py-4 sm:px-10">
        <div className="flex items-center gap-4 font-mono text-[12px] uppercase tracking-[0.08em] text-[#4B5046]">
          <span>Research</span><span aria-hidden>/</span>
          <span className="bg-[#0E110D] px-4 py-2 font-sans text-[15px] normal-case tracking-normal" style={{ color: LIME }}>Screener</span>
        </div>
        <div className="flex items-center gap-6">
          <div className="text-right text-[12px] text-[#4B5046]">
            <div className="font-mono uppercase tracking-[0.08em]">NAV {p.asOf ? formatISTDate(p.asOf) : "-"}</div>
            <div>AMFI + mfapi.in</div>
          </div>
          <button type="button" onClick={p.onUpload} className="bg-[#0E110D] px-6 py-3.5 text-[16px] text-white">↑ Upload portfolio PDF</button>
        </div>
      </div>

      <div className="grid gap-10 px-4 py-10 sm:px-10 lg:grid-cols-[300px_1fr]">
        <aside className="space-y-6 lg:border-r lg:border-[#D9DDD3] lg:pr-8">
          <div className="flex justify-between"><span className={label}>Your universe</span><span className={label} style={{ color: "#6B8A12" }}>{String(p.category.length).padStart(2, "0")}</span></div>
          <div className="text-[64px] leading-none text-[#6B8A12]">{p.loading ? "…" : p.total}<span className="ml-3 text-[20px] text-[#9AA093]">funds</span></div>
          <p className="border-b border-[#D9DDD3] pb-6 text-[16px] leading-6 text-[#6B7064]">{names}<br />Growth option</p>

          <div className="flex justify-between"><span className={label}>Categories</span><span className={label} style={{ color: "#6B8A12" }}>{picked.length} selected</span></div>
          {picked.map((c) => (
            <div key={c.key} className={`${box} flex items-center justify-between !py-3`}>
              <span className="flex items-center gap-3"><span className="grid h-5 w-5 place-items-center text-[13px]" style={{ background: LIME, color: INK }}>✓</span>{c.label}</span>
              <button type="button" aria-label={`Remove ${c.label}`} onClick={() => toggle(c.key)} className="text-[#9AA093]">✕</button>
            </div>
          ))}
          <button type="button" aria-expanded={edit} onClick={() => setEdit((v) => !v)} className="text-[16px] text-[#6B8A12]">Edit categories {edit ? "↑" : "↓"}</button>
          {edit && (
            <div className="space-y-2 bg-[#0E110D] p-3 text-[14px] text-[#EDF2E6]">
              <div role="tablist" className="flex flex-wrap gap-1">
                {p.groups.map((g) => (
                  <button key={g.group} role="tab" aria-selected={group === g.group} onClick={() => setGroup(g.group)}
                    className={`px-2 py-1 text-[12px] ${group === g.group ? "text-[#0E110D]" : "text-[#9AA093]"}`} style={group === g.group ? { background: LIME } : undefined}>{g.group}</button>
                ))}
              </div>
              {p.groups.find((g) => g.group === group)?.categories.map((c) => (
                <label key={c.key} className="flex cursor-pointer items-center gap-2">
                  <input type="checkbox" className="accent-[#D4F55A]" checked={p.category.includes(c.key)} onChange={() => toggle(c.key)} />
                  {c.label} <span className="text-[#7A7F76]">({c.count})</span>
                </label>
              ))}
            </div>
          )}

          <div className={label}>Plan</div>
          <div className="grid grid-cols-2 border border-[#1F2A1B] bg-[#0E110D] p-1" role="group" aria-label="Plan">
            {(["Regular", "Direct"] as const).map((x) => (
              <button key={x} type="button" aria-pressed={p.planValue === x} onClick={() => p.setPlan([x])}
                className={`py-3 text-[16px] ${p.planValue === x ? "bg-[#1B2417]" : "text-[#EDF2E6]"}`} style={p.planValue === x ? { color: LIME } : undefined}>{x}</button>
            ))}
          </div>
          <div className="flex justify-between border-b border-[#D9DDD3] pb-6 text-[16px] text-[#6B7064]"><span>Option</span><span className="text-[#B7BCAF]">Growth</span></div>

          <div className={label}>Quick screens</div>
          <button type="button" aria-pressed={p.recommended} onClick={p.toggleRec} className={quick(p.recommended)}>FH Recommended ({p.recCount})</button>
          <button type="button" aria-pressed={p.nextWave} onClick={p.toggleNextWave} className={quick(p.nextWave)}>FH Next Wave</button>
          <button type="button" aria-pressed={p.custom} onClick={p.toggleCustom} className={quick(p.custom)}>
            <span className={`${tag} block text-[#9AA093]`}>Custom</span>Manager 3y+ = 100%
          </button>

          <div className="border-t border-[#D9DDD3] pt-6">
            <button type="button" onClick={p.onAllFilters} className={`${box} text-[18px]`}>All filters <span aria-hidden>→</span></button>
          </div>
          <button type="button" onClick={p.onReset} className="block w-full text-center text-[16px] text-[#6B7064]">Reset filters</button>
        </aside>

        <main className="min-w-0 space-y-8">
          <div>
            <div className="flex justify-between"><span className={label} style={{ color: "#6B8A12" }}>Research / Fund screener</span><span className={label}>{String(p.views.length).padStart(2, "0")} research views</span></div>
            <h1 className="mt-5 text-[48px] font-medium leading-tight tracking-tight text-[#0E110D]">Mutual fund screener</h1>
            <p className="mt-2 text-[20px] text-[#4B5046]">One universe. Seven ways to find your next investment.</p>
          </div>

          <form onSubmit={(e) => { e.preventDefault(); p.onSearch(); }} role="search" className="flex items-center gap-4 bg-[#0E110D] px-5 py-5">
            <span aria-hidden style={{ color: LIME }}>⌕</span>
            <input value={p.query} onChange={(e) => p.setQuery(e.target.value)} placeholder="Search fund, AMC or scheme code" aria-label="Search fund, AMC or scheme code"
              className="min-w-0 flex-1 bg-transparent text-[20px] text-[#EDF2E6] outline-none placeholder:text-[#B7BCAF]" />
            <kbd className="border border-[#2F3A2A] px-3 py-1 font-mono text-[12px] text-[#9AA093]">/</kbd>
          </form>

          <div className="flex items-baseline justify-between">
            <h2 className="text-[26px] text-[#0E110D]">Choose your perspective</h2>
            <span className="text-[15px] text-[#6B7064]">Opens in a new tab ↗</span>
          </div>

          {first && (
            <a href={first.href} target="_blank" rel="noopener noreferrer" className="flex flex-wrap items-center justify-between gap-6 border border-[#1F2A1B] bg-[#141A10] px-8 py-8 text-[#EDF2E6]">
              <div className="flex min-w-0 items-center gap-10">
                <span className="font-mono text-[44px]" style={{ color: LIME }}>01</span>
                <div className="min-w-0">
                  <div className="flex items-center gap-4"><span className="text-[30px]">{first.title}</span><span className={`${tag} px-2 py-1`} style={{ background: LIME, color: INK }}>Start here</span></div>
                  <p className="mt-2 text-[18px] text-[#B7BCAF]">{first.text}</p>
                  <p className={`${tag} mt-3 flex flex-wrap gap-x-5`}><span style={{ color: LIME }}>{first.tag.split(" · ")[0]}</span>{first.tag.split(" · ").slice(1).map((t) => <span key={t} className="text-[#9AA093]">{t}</span>)}</p>
                </div>
              </div>
              <span className="px-6 py-4 text-[18px]" style={{ background: LIME, color: INK }}>Open {first.title} ↗</span>
            </a>
          )}

          <ul className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
            {rest.map((v, i) => (
              <li key={v.key}>
                <a href={v.href} target="_blank" rel="noopener noreferrer" className="flex h-full min-h-[270px] flex-col border border-[#1F2A1B] bg-[#0E110D] p-6 text-[#EDF2E6]">
                  <div className="flex justify-between font-mono text-[14px]" style={{ color: LIME }}><span>{String(i + 2).padStart(2, "0")}</span><span aria-hidden>↗</span></div>
                  <div className="mt-4 text-[26px]">{v.title}</div>
                  <p className="mt-3 flex-1 text-[17px] leading-7 text-[#B7BCAF]">{v.text}</p>
                  <div className="flex items-end justify-between"><span className={`${tag} text-[#9AA093]`}>{v.tag}</span><span className="text-[16px]" style={{ color: LIME }}>Explore</span></div>
                </a>
              </li>
            ))}
          </ul>
        </main>
      </div>

      <footer className="space-y-4 bg-[#0E110D] px-4 py-10 text-[14px] leading-6 text-[#B7BCAF] sm:px-10">
        <div className={label}>Understanding the research</div>
        <p>FH score (out of 100) combines fund manager and history, quartile consistency, risk-adjusted ratios, benchmark and category outperformance and the size of excess returns, minus penalties for failed tests plus a consistency adjustment. FH rating (1 to 5) is banded from that score, not Morningstar&apos;s. Click any score for the full breakdown, flags and data coverage, or the info icon for methodology.</p>
        <p>The Checklist tab keeps the older four-pillar score. Alpha, Beta and Treynor are measured against the median of the fund&apos;s category and plan, not an index. AUM is AMFI&apos;s latest quarterly average (all plans). Day, week and 52-week figures use the AMFI NAV history. Past performance is not a guide to future returns.</p>
      </footer>
    </div>
  );
}

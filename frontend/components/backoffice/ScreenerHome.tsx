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

const LIME = "var(--terminal-accent)";
const INK = "#FFFFFF";
const label = "font-mono text-[11px] uppercase tracking-[0.08em] text-terminal-secondary";
const box = "block w-full border border-terminal-border bg-terminal-surface px-4 py-4 text-left text-[16px] text-terminal-primary";
const tag = "font-mono text-[10px] uppercase tracking-[0.08em]";

/** "Choose your perspective" home of the mutual fund screener: filter rail plus one card per view. */
export default function ScreenerHome(p: Props) {
  const [edit, setEdit] = useState(false);
  const [group, setGroup] = useState("Equity");
  const all = p.groups.flatMap((g) => g.categories);
  const picked = all.filter((c) => p.category.includes(c.key));
  const toggle = (k: string) => p.setCategory(p.category.includes(k) ? p.category.filter((x) => x !== k) : [...p.category, k]);
  const [first, ...rest] = p.views;
  const names = picked.map((c) => c.label).join(" & ") || "All categories";
  const quick = (on: boolean) => `${box} ${on ? "!border-terminal-accent !text-terminal-accent" : ""}`;

  return (
    <div className="-mx-4 -my-4 text-terminal-primary sm:-mx-6">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-terminal-border px-4 py-4 sm:px-10">
        <div className="flex items-center gap-4 font-mono text-[12px] uppercase tracking-[0.08em] text-terminal-secondary">
          <span>Research</span><span aria-hidden>/</span>
          <span className="bg-terminal-accent px-4 py-2 font-sans text-[15px] normal-case tracking-normal text-white">Screener</span>
        </div>
        <div className="flex items-center gap-6">
          <div className="text-right text-[12px] text-terminal-secondary">
            <div className="font-mono uppercase tracking-[0.08em]">NAV {p.asOf ? formatISTDate(p.asOf) : "-"}</div>
            <div>AMFI + mfapi.in</div>
          </div>
          <button type="button" onClick={p.onUpload} className="bg-terminal-accent px-6 py-3.5 text-[16px] text-white">↑ Upload portfolio PDF</button>
        </div>
      </div>

      <div className="grid gap-10 px-4 py-10 sm:px-10 lg:grid-cols-[300px_1fr]">
        <aside className="space-y-6 lg:border-r lg:border-terminal-border lg:pr-8">
          <div className="flex justify-between"><span className={label}>Your universe</span><span className={label} style={{ color: "var(--terminal-accent)" }}>{String(p.category.length).padStart(2, "0")}</span></div>
          <div className="text-[64px] leading-none text-terminal-accent">{p.loading ? "…" : p.total}<span className="ml-3 text-[20px] text-terminal-secondary">funds</span></div>
          <p className="border-b border-terminal-border pb-6 text-[16px] leading-6 text-terminal-secondary">{names}<br />Growth option</p>

          <div className="flex justify-between"><span className={label}>Categories</span><span className={label} style={{ color: "var(--terminal-accent)" }}>{picked.length} selected</span></div>
          {picked.map((c) => (
            <div key={c.key} className={`${box} flex items-center justify-between !py-3`}>
              <span className="flex items-center gap-3"><span className="grid h-5 w-5 place-items-center text-[13px]" style={{ background: LIME, color: INK }}>✓</span>{c.label}</span>
              <button type="button" aria-label={`Remove ${c.label}`} onClick={() => toggle(c.key)} className="text-terminal-secondary">✕</button>
            </div>
          ))}
          <button type="button" aria-expanded={edit} onClick={() => setEdit((v) => !v)} className="text-[16px] text-terminal-accent">Edit categories {edit ? "↑" : "↓"}</button>
          {edit && (
            <div className="space-y-2 border border-terminal-border bg-terminal-surface p-3 text-[14px] text-terminal-primary">
              <div role="tablist" className="flex flex-wrap gap-1">
                {p.groups.map((g) => (
                  <button key={g.group} role="tab" aria-selected={group === g.group} onClick={() => setGroup(g.group)}
                    className={`px-2 py-1 text-[12px] ${group === g.group ? "text-white" : "text-terminal-secondary"}`} style={group === g.group ? { background: LIME } : undefined}>{g.group}</button>
                ))}
              </div>
              {p.groups.find((g) => g.group === group)?.categories.map((c) => (
                <label key={c.key} className="flex cursor-pointer items-center gap-2">
                  <input type="checkbox" className="accent-[var(--terminal-accent)]" checked={p.category.includes(c.key)} onChange={() => toggle(c.key)} />
                  {c.label} <span className="text-terminal-secondary">({c.count})</span>
                </label>
              ))}
            </div>
          )}

          <div className={label}>Plan</div>
          <div className="grid grid-cols-2 border border-terminal-border bg-terminal-surface p-1" role="group" aria-label="Plan">
            {(["Regular", "Direct"] as const).map((x) => (
              <button key={x} type="button" aria-pressed={p.planValue === x} onClick={() => p.setPlan([x])}
                className={`py-3 text-[16px] ${p.planValue === x ? "bg-terminal-accentBg" : "text-terminal-primary"}`} style={p.planValue === x ? { color: LIME } : undefined}>{x}</button>
            ))}
          </div>
          <div className="flex justify-between border-b border-terminal-border pb-6 text-[16px] text-terminal-secondary"><span>Option</span><span className="text-terminal-secondary">Growth</span></div>

          <div className={label}>Quick screens</div>
          <button type="button" aria-pressed={p.recommended} onClick={p.toggleRec} className={quick(p.recommended)}>FH Recommended ({p.recCount})</button>
          <button type="button" aria-pressed={p.nextWave} onClick={p.toggleNextWave} className={quick(p.nextWave)}>FH Next Wave</button>
          <button type="button" aria-pressed={p.custom} onClick={p.toggleCustom} className={quick(p.custom)}>
            <span className={`${tag} block text-terminal-secondary`}>Custom</span>Manager 3y+ = 100%
          </button>

          <div className="border-t border-terminal-border pt-6">
            <button type="button" onClick={p.onAllFilters} className={`${box} text-[18px]`}>All filters <span aria-hidden>→</span></button>
          </div>
          <button type="button" onClick={p.onReset} className="block w-full text-center text-[16px] text-terminal-secondary">Reset filters</button>
        </aside>

        <main className="min-w-0 space-y-8">
          <div>
            <div className="flex justify-between"><span className={label} style={{ color: "var(--terminal-accent)" }}>Research / Fund screener</span><span className={label}>{String(p.views.length).padStart(2, "0")} research views</span></div>
            <h1 className="mt-5 text-[48px] font-medium leading-tight tracking-tight text-terminal-primary">Mutual fund screener</h1>
            <p className="mt-2 text-[20px] text-terminal-secondary">One universe. Seven ways to find your next investment.</p>
          </div>

          <form onSubmit={(e) => { e.preventDefault(); p.onSearch(); }} role="search" className="flex items-center gap-4 border border-terminal-border bg-terminal-surface px-5 py-5">
            <span aria-hidden style={{ color: LIME }}>⌕</span>
            <input value={p.query} onChange={(e) => p.setQuery(e.target.value)} placeholder="Search fund, AMC or scheme code" aria-label="Search fund, AMC or scheme code"
              className="min-w-0 flex-1 bg-transparent text-[20px] text-terminal-primary outline-none placeholder:text-terminal-secondary" />
            <kbd className="border border-terminal-border px-3 py-1 font-mono text-[12px] text-terminal-secondary">/</kbd>
          </form>

          <div className="flex items-baseline justify-between">
            <h2 className="text-[26px] text-terminal-primary">Choose your perspective</h2>
            <span className="text-[15px] text-terminal-secondary">Opens in a new tab ↗</span>
          </div>

          {first && (
            <a href={first.href} target="_blank" rel="noopener noreferrer" className="flex flex-wrap items-center justify-between gap-6 border border-terminal-border bg-terminal-surface px-8 py-8 text-terminal-primary">
              <div className="flex min-w-0 items-center gap-10">
                <span className="font-mono text-[44px]" style={{ color: LIME }}>01</span>
                <div className="min-w-0">
                  <div className="flex items-center gap-4"><span className="text-[30px]">{first.title}</span><span className={`${tag} px-2 py-1`} style={{ background: LIME, color: INK }}>Start here</span></div>
                  <p className="mt-2 text-[18px] text-terminal-secondary">{first.text}</p>
                  <p className={`${tag} mt-3 flex flex-wrap gap-x-5`}><span style={{ color: LIME }}>{first.tag.split(" · ")[0]}</span>{first.tag.split(" · ").slice(1).map((t) => <span key={t} className="text-terminal-secondary">{t}</span>)}</p>
                </div>
              </div>
              <span className="px-6 py-4 text-[18px]" style={{ background: LIME, color: INK }}>Open {first.title} ↗</span>
            </a>
          )}

          <ul className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
            {rest.map((v, i) => (
              <li key={v.key}>
                <a href={v.href} target="_blank" rel="noopener noreferrer" className="flex h-full min-h-[270px] flex-col border border-terminal-border bg-terminal-surface p-6 text-terminal-primary">
                  <div className="flex justify-between font-mono text-[14px]" style={{ color: LIME }}><span>{String(i + 2).padStart(2, "0")}</span><span aria-hidden>↗</span></div>
                  <div className="mt-4 text-[26px]">{v.title}</div>
                  <p className="mt-3 flex-1 text-[17px] leading-7 text-terminal-secondary">{v.text}</p>
                  <div className="flex items-end justify-between"><span className={`${tag} text-terminal-secondary`}>{v.tag}</span><span className="text-[16px]" style={{ color: LIME }}>Explore</span></div>
                </a>
              </li>
            ))}
          </ul>
        </main>
      </div>

      <footer className="space-y-4 bg-terminal-surface px-4 py-10 text-[14px] leading-6 text-terminal-secondary sm:px-10">
        <div className={label}>Understanding the research</div>
        <p>FH score (out of 100) combines fund manager and history, quartile consistency, risk-adjusted ratios, benchmark and category outperformance and the size of excess returns, minus penalties for failed tests plus a consistency adjustment. FH rating (1 to 5) is banded from that score, not Morningstar&apos;s. Click any score for the full breakdown, flags and data coverage, or the info icon for methodology.</p>
        <p>The Checklist tab keeps the older four-pillar score. Alpha, Beta and Treynor are measured against the median of the fund&apos;s category and plan, not an index. AUM is AMFI&apos;s latest quarterly average (all plans). Day, week and 52-week figures use the AMFI NAV history. Past performance is not a guide to future returns.</p>
      </footer>
    </div>
  );
}

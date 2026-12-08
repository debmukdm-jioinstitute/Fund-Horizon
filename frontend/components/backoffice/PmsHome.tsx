"use client";

import React from "react";
import { formatISTDate } from "@/lib/terminal-format";
import type { HomeView } from "@/components/backoffice/ScreenerHome";

interface Props {
  views: HomeView[];
  total: number;
  loading: boolean;
  asOf?: string;
  approaches: string[];
  approach: string;
  setApproach: (a: string) => void;
  benchmarks: string[];
  benchmark: string;
  setBenchmark: (b: string) => void;
  recCount: number;
  recommended: boolean;
  toggleRec: () => void;
  query: string;
  setQuery: (q: string) => void;
  onSearch: () => void;
  onReset: () => void;
}

const LIME = "var(--terminal-accent)";
const INK = "#FFFFFF";
const label = "font-mono text-[11px] uppercase tracking-[0.08em] text-terminal-secondary";
const box = "block w-full border border-terminal-border bg-terminal-surface px-4 py-4 text-left text-[16px] text-terminal-primary";
const tag = "font-mono text-[10px] uppercase tracking-[0.08em]";

/** Dark "choose your perspective" home of the PMS tracker; same design language as ScreenerHome. */
export default function PmsHome(p: Props) {
  const [first, ...rest] = p.views;
  const select = `${box} !py-3 cursor-pointer`;

  return (
    <div className="-m-3 text-terminal-primary sm:-m-4 md:-m-5">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-terminal-border px-4 py-4 sm:px-10">
        <div className="flex items-center gap-4 font-mono text-[12px] uppercase tracking-[0.08em] text-terminal-secondary">
          <span>Research</span><span aria-hidden>/</span>
          <span className="bg-terminal-accent px-4 py-2 font-sans text-[15px] normal-case tracking-normal text-white">PMS</span>
        </div>
        <div className="text-right text-[12px] text-terminal-secondary">
          <div className="font-mono uppercase tracking-[0.08em]">{p.asOf ? `As of ${formatISTDate(p.asOf)}` : "As-of date not in this APMI snapshot"}</div>
          <a href="https://www.apmiindia.org" target="_blank" rel="noreferrer" className="underline">APMI Disclosures ↗</a>
        </div>
      </div>

      <div className="grid gap-10 px-4 py-10 sm:px-10 lg:grid-cols-[300px_1fr]">
        <aside className="space-y-6 lg:border-r lg:border-terminal-border lg:pr-8">
          <div className={label}>Your universe</div>
          <div className="text-[64px] leading-none text-terminal-accent">{p.loading ? "…" : p.total}<span className="ml-3 text-[20px] text-terminal-secondary">strategies</span></div>
          <p className="border-b border-terminal-border pb-6 text-[16px] leading-6 text-terminal-secondary">{p.approach === "all" ? "All approaches" : p.approach === "fh-recommended" ? "FH Recommended" : p.approach}<br />{p.benchmark}</p>

          <label className={label} htmlFor="pms-approach">Approach</label>
          <select id="pms-approach" value={p.approach} onChange={(e) => p.setApproach(e.target.value)} className={select}>
            <option value="all">All approaches</option>
            {p.approaches.map((a) => <option key={a} value={a}>{a}</option>)}
          </select>

          <label className={label} htmlFor="pms-benchmark">Benchmark</label>
          <select id="pms-benchmark" value={p.benchmark} onChange={(e) => p.setBenchmark(e.target.value)} className={select}>
            {p.benchmarks.map((b) => <option key={b} value={b}>{b}</option>)}
          </select>

          <div className={label}>Quick screens</div>
          <button type="button" aria-pressed={p.recommended} onClick={p.toggleRec} className={`${box} ${p.recommended ? "!border-terminal-accent !text-terminal-accent" : ""}`}>FH Recommended ({p.recCount})</button>

          <button type="button" onClick={p.onReset} className="block w-full border-t border-terminal-border pt-6 text-center text-[16px] text-terminal-secondary">Reset filters</button>
        </aside>

        <main className="min-w-0 space-y-8">
          <div>
            <div className="flex justify-between"><span className={label} style={{ color: "var(--terminal-accent)" }}>Research / PMS tracker</span><span className={label}>{String(p.views.length).padStart(2, "0")} research views</span></div>
            <h1 className="mt-5 text-[48px] font-medium leading-tight tracking-tight text-terminal-primary">PMS performance &amp; strategy tracker</h1>
            <p className="mt-2 text-[20px] text-terminal-secondary">One universe. {p.views.length} ways to find your next strategy.</p>
          </div>

          <form onSubmit={(e) => { e.preventDefault(); p.onSearch(); }} role="search" className="flex items-center gap-4 border border-terminal-border bg-terminal-surface px-5 py-5">
            <span aria-hidden style={{ color: LIME }}>⌕</span>
            <input value={p.query} onChange={(e) => p.setQuery(e.target.value)} placeholder="Search PMS provider, strategy or manager" aria-label="Search PMS provider, strategy or manager"
              className="min-w-0 flex-1 bg-transparent text-[20px] text-terminal-primary outline-none placeholder:text-terminal-secondary" />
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
        <p>Returns, AUM and strategy details come from APMI disclosures. FH score and signal are recalculated against the benchmark you choose. Past performance is not a guide to future returns.</p>
      </footer>
    </div>
  );
}

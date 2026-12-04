"use client";

import React from "react";
import Link from "next/link";
import type { HomeView } from "@/components/backoffice/ScreenerHome";

/** Shared look of the MF screener home: white page, ink boxes, lime accent, mono labels. */
export const LIME = "var(--terminal-accent)";
export const INK = "#FFFFFF";
export const label = "font-mono text-[11px] uppercase tracking-[0.08em] text-terminal-secondary";
export const box = "block w-full border border-terminal-border bg-terminal-surface px-4 py-4 text-left text-[16px] text-terminal-primary";
export const tag = "font-mono text-[10px] uppercase tracking-[0.08em]";
/** Ink button / lime button for page actions. */
export const inkBtn = "inline-flex items-center justify-center gap-2 bg-terminal-accent px-5 py-3 text-[15px] text-white disabled:opacity-50";
export const limeBtn = "inline-flex items-center justify-center gap-2 px-5 py-3 text-[15px] text-white disabled:opacity-50";
export const limeStyle = { background: LIME } as const;

export interface HomeProps {
  /** Pill after "Research /" in the top bar. */
  badge: string;
  /** Right side of the top bar. */
  meta?: React.ReactNode;
  /** Left filter rail content; omit for a full-width page. */
  rail?: React.ReactNode;
  kicker: string;
  title: string;
  subtitle: string;
  views: HomeView[];
  /** Opens cards in a new tab (MF/PMS behaviour); default same tab. */
  newTab?: boolean;
  search?: { value: string; set: (v: string) => void; onSubmit: () => void; placeholder: string };
  footerTitle?: string;
  footer?: React.ReactNode;
  children?: React.ReactNode;
}

export function TopBar({ badge, meta }: { badge: string; meta?: React.ReactNode }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-b border-terminal-border px-4 py-4 sm:px-10">
      <div className="flex items-center gap-4 font-mono text-[12px] uppercase tracking-[0.08em] text-terminal-secondary">
        <span>Research</span><span aria-hidden>/</span>
        <span className="bg-terminal-accent px-4 py-2 font-sans text-[15px] normal-case tracking-normal text-white">{badge}</span>
      </div>
      {meta}
    </div>
  );
}

function Card({ v, n, big, newTab }: { v: HomeView; n: number; big?: boolean; newTab?: boolean }) {
  const t = v.tag.split(" · ");
  const props = newTab ? { target: "_blank", rel: "noopener noreferrer" } : {};
  const Cmp = v.href.startsWith("/") && !v.href.includes("#") ? Link : "a";
  if (big)
    return (
      <Cmp href={v.href} {...props} data-tilt className="flex flex-wrap items-center justify-between gap-6 border border-terminal-border bg-terminal-surface px-8 py-8 text-terminal-primary">
        <div className="flex min-w-0 items-center gap-10">
          <span className="font-mono text-[44px]" style={{ color: LIME }}>{String(n).padStart(2, "0")}</span>
          <div className="min-w-0">
            <div className="flex items-center gap-4"><span className="text-[30px]">{v.title}</span><span className={`${tag} px-2 py-1`} style={{ background: LIME, color: INK }}>Start here</span></div>
            <p className="mt-2 text-[18px] text-terminal-secondary">{v.text}</p>
            <p className={`${tag} mt-3 flex flex-wrap gap-x-5`}><span style={{ color: LIME }}>{t[0]}</span>{t.slice(1).map((x) => <span key={x} className="text-terminal-secondary">{x}</span>)}</p>
          </div>
        </div>
        <span className="px-6 py-4 text-[18px]" style={{ background: LIME, color: INK }}>Open {v.title} ↗</span>
      </Cmp>
    );
  return (
    <Cmp href={v.href} {...props} data-tilt className="flex h-full min-h-[240px] flex-col border border-terminal-border bg-terminal-surface p-6 text-terminal-primary">
      <div className="flex justify-between font-mono text-[14px]" style={{ color: LIME }}><span>{String(n).padStart(2, "0")}</span><span aria-hidden>↗</span></div>
      <div className="mt-4 text-[26px]">{v.title}</div>
      <p className="mt-3 flex-1 text-[17px] leading-7 text-terminal-secondary">{v.text}</p>
      <div className="flex items-end justify-between"><span className={`${tag} text-terminal-secondary`}>{v.tag}</span><span className="text-[16px]" style={{ color: LIME }}>Explore</span></div>
    </Cmp>
  );
}

/** Generic "choose your perspective" home: optional filter rail plus one dark card per view. */
export default function PerspectiveHome(p: HomeProps) {
  const [first, ...rest] = p.views;
  return (
    <div className="-mx-4 -my-4 text-terminal-primary sm:-mx-6">
      <TopBar badge={p.badge} meta={p.meta} />
      <div className={`grid gap-10 px-4 py-10 sm:px-10 ${p.rail ? "lg:grid-cols-[300px_1fr]" : ""}`}>
        {p.rail && <aside className="space-y-6 lg:border-r lg:border-terminal-border lg:pr-8">{p.rail}</aside>}
        <main className="min-w-0 space-y-8">
          <div>
            <div className="flex justify-between"><span className={label} style={{ color: "var(--terminal-accent)" }}>{p.kicker}</span><span className={label}>{String(p.views.length).padStart(2, "0")} views</span></div>
            <h1 className="mt-5 text-[34px] font-medium leading-tight tracking-tight sm:text-[48px]">{p.title}</h1>
            <p className="mt-2 text-[18px] text-terminal-secondary sm:text-[20px]">{p.subtitle}</p>
          </div>
          {p.search && (
            <form onSubmit={(e) => { e.preventDefault(); p.search!.onSubmit(); }} role="search" className="flex items-center gap-4 bg-terminal-surface px-5 py-5">
              <span aria-hidden style={{ color: LIME }}>⌕</span>
              <input value={p.search.value} onChange={(e) => p.search!.set(e.target.value)} placeholder={p.search.placeholder} aria-label={p.search.placeholder}
                className="min-w-0 flex-1 bg-transparent text-[20px] text-terminal-primary outline-none placeholder:text-terminal-secondary" />
            </form>
          )}
          {p.children}
          <div className="flex items-baseline justify-between">
            <h2 className="text-[26px]">Choose your perspective</h2>
            {p.newTab && <span className="text-[15px] text-terminal-secondary">Opens in a new tab ↗</span>}
          </div>
          {first && <Card v={first} n={1} big newTab={p.newTab} />}
          <ul className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
            {rest.map((v, i) => <li key={v.key}><Card v={v} n={i + 2} newTab={p.newTab} /></li>)}
          </ul>
        </main>
      </div>
      {p.footer && (
        <footer className="space-y-4 bg-terminal-surface px-4 py-10 text-[14px] leading-6 text-terminal-secondary sm:px-10">
          <div className={label}>{p.footerTitle ?? "Good to know"}</div>
          {p.footer}
        </footer>
      )}
    </div>
  );
}

/** Inner page in the same frame: top bar, mono kicker, title; body is the page's own content. */
export function ResearchFrame(p: { badge: string; title?: string; subtitle?: string; back?: { label: string; href: string; onClick?: () => void }; actions?: React.ReactNode; meta?: React.ReactNode; rail?: React.ReactNode; kicker?: string; children: React.ReactNode }) {
  return (
    <div className="-mx-4 -my-4 min-h-screen text-terminal-primary sm:-mx-6">
      <TopBar badge={p.badge} meta={p.meta} />
      <div className={`px-4 py-8 sm:px-10 ${p.rail ? "grid gap-10 lg:grid-cols-[300px_1fr]" : ""}`}>
        {p.rail && <aside className="space-y-6 lg:border-r lg:border-terminal-border lg:pr-8">{p.rail}</aside>}
        <div className="min-w-0 space-y-6">
        {(p.title || p.back || p.actions) && <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            {p.back && (p.back.onClick
              ? <button type="button" onClick={p.back.onClick} className={`${label} hover:underline`} style={{ color: "var(--terminal-accent)" }}>← {p.back.label}</button>
              : <Link href={p.back.href} className={`${label} hover:underline`} style={{ color: "var(--terminal-accent)" }}>← {p.back.label}</Link>)}
            {p.kicker && <span className={label} style={{ color: "var(--terminal-accent)" }}>{p.kicker}</span>}
            {p.title && <h1 className="mt-2 text-[24px] font-medium leading-tight tracking-tight sm:text-[30px]">{p.title}</h1>}
            {p.subtitle && <p className="mt-1 text-[17px] text-terminal-secondary">{p.subtitle}</p>}
          </div>
          {p.actions && <div className="flex flex-wrap gap-3">{p.actions}</div>}
        </div>}
        {p.children}
        </div>
      </div>
    </div>
  );
}

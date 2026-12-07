"use client";

import { useEffect, useRef, useState } from "react";

export interface FundTab { id: string; label: string; icon?: IconName }

const ICONS = {
  back: "M19 12H5M12 19l-7-7 7-7",
  line: "M3 3v18h18M7 15l4-4 3 3 6-6",
  trend: "M3 17l6-6 4 4 8-8M15 7h6v6",
  bars: "M4 21V11h4v10M10 21V4h4v17M16 21v-7h4v7",
  calculator: "M6 3h12a1 1 0 011 1v16a1 1 0 01-1 1H6a1 1 0 01-1-1V4a1 1 0 011-1zM8 7h8M8 12h.01M12 12h.01M16 12h.01M8 16h.01M12 16h.01M16 16h.01",
  pie: "M12 3a9 9 0 109 9h-9zM16 3.9A9 9 0 0120.1 8H16z",
  donut: "M12 3a9 9 0 100 18 9 9 0 000-18zM12 8a4 4 0 100 8 4 4 0 000-8zM12 3v5",
  wallet: "M3 7a2 2 0 012-2h13v3M3 7v11a2 2 0 002 2h15V8H5a2 2 0 01-2-1zM16 14h.01",
  grid: "M4 4h7v9H4zM13 4h7v5h-7zM13 11h7v9h-7zM4 15h7v5H4z",
  info: "M12 3a9 9 0 100 18 9 9 0 000-18zM12 11v5M12 8h.01",
  compare: "M4 8h15l-4-4M20 16H5l4 4",
  help: "M12 3a9 9 0 100 18 9 9 0 000-18zM9.5 9.5a2.5 2.5 0 115 0c0 1.5-2.5 2-2.5 3.5M12 17h.01",
  star: "M12 3l2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3 6.4 20.2 7.5 14 3 9.6l6.2-.9z",
  bookmark: "M6 3h12v18l-6-4-6 4zM12 7v6M9 10h6",
  copy: "M9 9h11v11H9zM5 15H4V4h11v1",
  external: "M7 17L17 7M8 7h9v9",
  left: "M15 18l-6-6 6-6",
  right: "M9 18l6-6-6-6",
};
export type IconName = keyof typeof ICONS;
export const Icon = ({ name, className = "h-4 w-4" }: { name: IconName; className?: string }) => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className={`shrink-0 ${className}`}><path d={ICONS[name]} /></svg>
);

const BOX = "rounded-[6px] border border-[#1B2B45]/25 bg-white/80 dark:border-[#2B3644] dark:bg-[#171E27]";

const BAR = 52; // height of this bar

/** Sticky section tabs: click smooth-scrolls to the section, scrolling highlights the section in view. */
/** The bar sticks under a sticky <header> if the page has one (backoffice shell ~128px); its height is measured live. */
export default function FundTabs({ tabs, boxed = false, barCls = "bg-[var(--terminal-bg)]", activeCls = "border-[#0176D3] font-semibold text-[#0176D3] dark:border-[#1B96FF] dark:text-[#1B96FF]", idleCls = "border-transparent opacity-70 hover:opacity-100 text-slate-600 dark:text-slate-400" }: { tabs: FundTab[]; barCls?: string; activeCls?: string; idleCls?: string; boxed?: boolean }) {
  const [top, setTop] = useState(0);
  const OFFSET = top + BAR;
  useEffect(() => {
    const h = document.querySelector("header.sticky");
    if (!h) return;
    const measure = () => setTop(Math.round(h.getBoundingClientRect().height));
    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(h);
    return () => ro.disconnect();
  }, []);
  const [active, setActive] = useState(tabs[0]?.id);
  const lock = useRef(false);
  const bar = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const els = tabs.map((t) => document.getElementById(t.id)).filter((e): e is HTMLElement => !!e);
    const io = new IntersectionObserver(
      (entries) => {
        if (lock.current) return;
        const hit = entries.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)[0];
        if (hit) setActive(hit.target.id);
      },
      { rootMargin: `-${OFFSET + 8}px 0px -65% 0px` },
    );
    els.forEach((e) => io.observe(e));
    // The last section can be too short to reach the observer band, so the page bottom means "last tab".
    const onScroll = () => {
      if (!lock.current && window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4) setActive(tabs[tabs.length - 1].id);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => { io.disconnect(); window.removeEventListener("scroll", onScroll); };
  }, [tabs, OFFSET]);

  useEffect(() => {
    const btn = bar.current?.querySelector<HTMLElement>(`[data-tab="${active}"]`);
    if (!btn || !bar.current) return;
    const { offsetLeft, offsetWidth } = btn;
    bar.current.scrollTo({ left: offsetLeft - (bar.current.clientWidth - offsetWidth) / 2, behavior: "smooth" });
  }, [active]);

  const go = (id: string) => {
    const el = document.getElementById(id);
    if (!el) return;
    setActive(id);
    lock.current = true; // ignore the observer while the programmatic scroll runs
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - OFFSET, behavior: reduce ? "auto" : "smooth" });
    window.setTimeout(() => { lock.current = false; window.dispatchEvent(new Event("scroll")); }, 700);
  };

  const arrow = (dir: -1 | 1) => (
    <button type="button" aria-label={dir < 0 ? "Scroll tabs left" : "Scroll tabs right"} onClick={() => bar.current?.scrollBy({ left: dir * 240, behavior: "smooth" })}
      className={`flex w-10 shrink-0 items-center justify-center text-[#5B6B85] hover:text-[#004AC6] dark:text-[#A8B4C4] ${BOX}`}>
      <Icon name={dir < 0 ? "left" : "right"} />
    </button>
  );

  return (
    <nav aria-label="Fund sections" style={{ top }} className={`sticky z-30 ${boxed ? "flex items-stretch gap-2 py-1" : "-mx-1 px-1 pt-1 shadow-sm"} ${barCls}`}>
      {boxed && arrow(-1)}
      <div ref={bar} role="tablist" className={`no-scrollbar relative flex overflow-x-auto whitespace-nowrap ${boxed ? `min-w-0 flex-1 ${BOX}` : "gap-6 sm:gap-9"}`}>
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            data-tab={t.id}
            aria-selected={active === t.id}
            onClick={() => go(t.id)}
            className={`shrink-0 text-sm transition-colors duration-200 ${boxed ? "inline-flex items-center gap-1.5 px-3.5 py-2.5 font-medium" : "border-b-2 py-3"} ${
              active === t.id ? activeCls : idleCls
            }`}
          >
            {t.icon && <Icon name={t.icon} />}
            {t.label}
          </button>
        ))}
      </div>
      {boxed && arrow(1)}
    </nav>
  );
}

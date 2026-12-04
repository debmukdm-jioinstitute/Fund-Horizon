"use client";

import React, { useLayoutEffect, useRef, useState } from "react";

export interface NavItem { key: string; label: string; icon: string; text: string }

/** Prism view rail: a mint highlight glides to the hovered/focused tab and a preview pops out beneath it. */
export default function ViewNav({ items, active, onSelect }: { items: NavItem[]; active: string; onSelect: (key: string) => void }) {
  const [hot, setHot] = useState<string | null>(null);
  const [box, setBox] = useState<{ x: number; w: number } | null>(null);
  const refs = useRef<Record<string, HTMLButtonElement | null>>({});
  const target = hot ?? active;

  useLayoutEffect(() => {
    const el = refs.current[target];
    if (el) setBox({ x: el.offsetLeft, w: el.offsetWidth });
  }, [target, items]);

  // Phones scroll the rail: bring the chosen view into sight.
  useLayoutEffect(() => { refs.current[active]?.scrollIntoView({ inline: "nearest", block: "nearest" }); }, [active]);

  const hovered = hot ? items.find((i) => i.key === hot) : null;
  return (
    <div className="relative z-30" onMouseLeave={() => setHot(null)}>
      <div role="tablist" aria-label="Research views" className="relative flex items-center gap-1 overflow-x-auto border border-terminal-border bg-terminal-surface [scrollbar-width:none]">
        {box && (
          <span aria-hidden className="pointer-events-none absolute inset-y-0 left-0 bg-terminal-accent shadow-[0_8px_24px_-8px_rgba(26,115,232,0.55)] transition-[transform,width,opacity] duration-300 ease-[cubic-bezier(0.22,1,0.36,1)]" style={{ width: box.w, transform: `translateX(${box.x}px)`, opacity: hot && hot !== active ? 0.28 : 1 }} />
        )}
        {items.map((it, i) => {
          const on = target === it.key;
          return (
            <button
              key={it.key}
              ref={(el) => { refs.current[it.key] = el; }}
              type="button"
              role="tab"
              aria-selected={active === it.key}
              onClick={() => onSelect(it.key)}
              onMouseEnter={() => setHot(it.key)}
              onFocus={() => setHot(it.key)}
              onBlur={() => setHot(null)}
              className={`relative z-10 flex shrink-0 items-center gap-2 h-12 px-5 text-[14px] whitespace-nowrap transition-[color,transform] duration-200 ${active === it.key ? "bg-terminal-accent font-bold text-white" : on ? "text-terminal-primary -translate-y-px" : "text-terminal-secondary"}`}
            >
              {active === it.key && <span className="text-[10px] tabular-nums text-white/80">{String(i + 1).padStart(2, "0")}</span>}
              {it.label}
            </button>
          );
        })}
      </div>
      {hovered && box && (
        <div
          key={hovered.key}
          role="tooltip"
          className="fh-pop pointer-events-none absolute top-full z-30 mt-2 w-64 border border-terminal-border bg-terminal-surface p-3.5 shadow-[0_24px_50px_-18px_rgba(26,115,232,0.35)] max-[640px]:hidden"
          style={{ left: Math.max(0, Math.min(box.x + box.w / 2 - 128, (refs.current[hovered.key]?.parentElement?.clientWidth ?? 9999) - 256)) }}
        >
          <div className="flex items-center gap-2 text-[13px] font-medium text-terminal-primary"><span aria-hidden className="text-[18px]">{hovered.icon}</span>{hovered.label}</div>
          <p className="mt-1.5 text-[12px] leading-5 text-terminal-secondary">{hovered.text}</p>
        </div>
      )}
    </div>
  );
}

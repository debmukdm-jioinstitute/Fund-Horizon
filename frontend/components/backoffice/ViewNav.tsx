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
    <div className="relative" onMouseLeave={() => setHot(null)}>
      <div role="tablist" aria-label="Research views" className="relative flex items-center gap-1 overflow-x-auto rounded-xl bg-[#0c1321] p-1.5 shadow-[0_14px_34px_-18px_rgba(12,19,33,0.8)] [scrollbar-width:none]">
        {box && (
          <span aria-hidden className="pointer-events-none absolute top-1.5 bottom-1.5 left-0 rounded-lg bg-[#bdf9f2] shadow-[0_0_24px_-4px_rgba(126,232,234,0.7)] transition-[transform,width,opacity] duration-300 ease-[cubic-bezier(0.22,1,0.36,1)]" style={{ width: box.w, transform: `translateX(${box.x}px)`, opacity: hot && hot !== active ? 0.5 : 1 }} />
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
              className={`relative z-10 flex shrink-0 items-center gap-2 rounded-lg px-3.5 py-2.5 text-[13px] font-medium whitespace-nowrap transition-[color,transform] duration-200 ${on ? "text-[#0c1321] -translate-y-px" : "text-[#8199b4]"}`}
            >
              <span className={`text-[10px] tabular-nums transition-opacity ${on ? "opacity-70" : "opacity-50"}`}>{String(i + 1).padStart(2, "0")}</span>
              {it.label}
              {active === it.key && <span aria-hidden className="text-[11px]">✓</span>}
            </button>
          );
        })}
      </div>
      {hovered && box && (
        <div
          key={hovered.key}
          role="tooltip"
          className="fh-pop pointer-events-none absolute top-full z-30 mt-2 w-64 rounded-xl border border-[#47748a] bg-[#10243b] p-3.5 shadow-[0_24px_50px_-18px_rgba(16,36,59,0.9)] max-[640px]:hidden"
          style={{ left: Math.max(0, Math.min(box.x + box.w / 2 - 128, (refs.current[hovered.key]?.parentElement?.clientWidth ?? 9999) - 256)) }}
        >
          <div className="flex items-center gap-2 text-[13px] font-medium text-[#d8e9f6]"><span aria-hidden className="text-[18px]">{hovered.icon}</span>{hovered.label}</div>
          <p className="mt-1.5 text-[12px] leading-5 text-[#a0b3cf]">{hovered.text}</p>
        </div>
      )}
    </div>
  );
}

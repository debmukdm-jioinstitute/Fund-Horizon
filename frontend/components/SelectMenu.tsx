"use client";

import { useEffect, useRef, useState } from "react";

/**
 * Site-wide dropdown design. Every native <select> keeps working as before (value, onChange, forms, a11y); this only
 * swaps its pop-up list for a themed one. Opt out with data-native on a select. multiple/size>1 lists stay native.
 */
type Item = { group: string } | { value: string; label: string; disabled: boolean; selected: boolean };
type Open = { sel: HTMLSelectElement; rect: DOMRect; items: Item[]; active: number };

const GAP = 6;
const MAX_H = 320;
const ROW_H = 44;

const eligible = (t: EventTarget | null): HTMLSelectElement | null => {
  const s = (t as HTMLElement | null)?.closest?.("select") as HTMLSelectElement | null;
  return s && !s.multiple && s.size <= 1 && !s.disabled && !s.hasAttribute("data-native") ? s : null;
};
const read = (sel: HTMLSelectElement): Item[] => {
  const out: Item[] = [];
  const opt = (o: HTMLOptionElement) => !o.hidden && out.push({ value: o.value, label: o.text, disabled: o.disabled, selected: o.selected });
  Array.from(sel.children).forEach((c) => {
    if (c instanceof HTMLOptGroupElement) { out.push({ group: c.label }); Array.from(c.children).forEach((o) => opt(o as HTMLOptionElement)); }
    else opt(c as HTMLOptionElement);
  });
  return out;
};
const isOpt = (i: Item): i is Extract<Item, { value: string }> => "value" in i;
const step = (items: Item[], from: number, dir: 1 | -1) => {
  for (let i = from + dir; i >= 0 && i < items.length; i += dir) { const it = items[i]; if (isOpt(it) && !it.disabled) return i; }
  return from;
};

export default function SelectMenu() {
  const [o, setO] = useState<Open | null>(null);
  const menu = useRef<HTMLDivElement>(null);
  const cur = useRef<Open | null>(null);
  const pick = useRef<(a: Open, i: number) => void>(() => {});
  cur.current = o;

  useEffect(() => {
    const close = () => {
      cur.current?.sel.removeAttribute("aria-expanded");
      setO(null);
    };
    const choose = (open: Open, i: number) => {
      const it = open.items[i];
      if (!isOpt(it) || it.disabled) return;
      // The native setter bypasses React's value tracker, so a controlled select still sees the change.
      Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value")?.set?.call(open.sel, it.value);
      open.sel.dispatchEvent(new Event("input", { bubbles: true }));
      open.sel.dispatchEvent(new Event("change", { bubbles: true }));
      close();
      open.sel.focus();
    };
    const show = (sel: HTMLSelectElement) => {
      const items = read(sel);
      sel.setAttribute("aria-expanded", "true");
      setO({ sel, rect: sel.getBoundingClientRect(), items, active: Math.max(0, items.findIndex((i) => isOpt(i) && i.selected)) });
    };
    const down = (e: MouseEvent) => {
      const sel = eligible(e.target);
      if (sel) {
        e.preventDefault(); // stops the browser's own list
        sel.focus();
        if (cur.current?.sel === sel) close(); else { close(); show(sel); }
      } else if (cur.current && !menu.current?.contains(e.target as Node)) close();
    };
    const key = (e: KeyboardEvent) => {
      const open = cur.current;
      if (!open) {
        const sel = eligible(e.target);
        if (sel && (e.key === " " || (e.altKey && e.key === "ArrowDown"))) { e.preventDefault(); show(sel); }
        return;
      }
      const go = (n: number) => { e.preventDefault(); setO({ ...open, active: n }); };
      if (e.key === "ArrowDown") go(step(open.items, open.active, 1));
      else if (e.key === "ArrowUp") go(step(open.items, open.active, -1));
      else if (e.key === "Home") go(step(open.items, -1, 1));
      else if (e.key === "End") go(step(open.items, open.items.length, -1));
      else if (e.key === "Enter" || e.key === " ") { e.preventDefault(); choose(open, open.active); }
      else if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); close(); }
      else if (e.key === "Tab") close();
    };
    const scroll = (e: Event) => { if (cur.current && !menu.current?.contains(e.target as Node)) close(); };
    pick.current = choose;
    document.addEventListener("mousedown", down, true);
    document.addEventListener("keydown", key, true);
    document.addEventListener("scroll", scroll, true);
    window.addEventListener("resize", close);
    return () => {
      document.removeEventListener("mousedown", down, true);
      document.removeEventListener("keydown", key, true);
      document.removeEventListener("scroll", scroll, true);
      window.removeEventListener("resize", close);
    };
  }, []);

  useEffect(() => { menu.current?.querySelector('[data-active="true"]')?.scrollIntoView({ block: "nearest" }); }, [o?.active]);

  if (!o) return null;
  const rows = o.items.length;
  const want = Math.min(MAX_H, rows * ROW_H + 12);
  const below = window.innerHeight - o.rect.bottom - GAP - 8;
  const up = below < want && o.rect.top > below;
  const maxHeight = Math.max(120, Math.min(MAX_H, up ? o.rect.top - GAP - 8 : below));
  const style: React.CSSProperties = {
    position: "fixed", left: Math.min(o.rect.left, Math.max(8, window.innerWidth - Math.max(o.rect.width, 240) - 8)),
    width: Math.max(o.rect.width, 240), maxHeight, ...(up ? { bottom: window.innerHeight - o.rect.top + GAP } : { top: o.rect.bottom + GAP }),
  };

  return (
    <div ref={menu} role="listbox" style={style} className="fh-pop z-[200] overflow-auto rounded-2xl border border-[#D6E3F7] bg-white p-1.5 shadow-[0_24px_60px_-18px_rgba(26,115,232,0.4)] dark:border-[#26344A] dark:bg-[#12233A]">
      {o.items.map((it, i) =>
        isOpt(it) ? (
          <div
            key={i} role="option" aria-selected={it.selected} aria-disabled={it.disabled} data-active={i === o.active}
            onMouseEnter={() => !it.disabled && setO({ ...o, active: i })}
            onMouseDown={(e) => e.preventDefault()}
            onClick={() => pick.current(o, i)}
            className={`flex cursor-pointer items-center justify-between gap-3 rounded-xl px-3.5 py-2.5 text-[15px] leading-5 text-terminal-primary ${
              it.disabled ? "cursor-not-allowed opacity-40" : it.selected ? "bg-[#E3EEFF] font-semibold dark:bg-[#11304F]" : i === o.active ? "bg-[#EEF4FF] ring-1 ring-inset ring-[#D6E3F7] dark:bg-[#16243A] dark:ring-[#26344A]" : ""
            }`}
          >
            <span className="min-w-0">{it.label}</span>
            {it.selected && (
              <svg aria-hidden className="h-4 w-4 shrink-0 text-terminal-accent" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5} strokeLinecap="round" strokeLinejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5" /></svg>
            )}
          </div>
        ) : (
          <div key={i} className="px-3.5 pb-1 pt-2.5 text-[11px] font-medium uppercase tracking-[0.08em] text-terminal-secondary">{it.group}</div>
        ),
      )}
    </div>
  );
}

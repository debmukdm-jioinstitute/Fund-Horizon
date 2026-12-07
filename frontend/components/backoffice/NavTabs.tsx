"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import {
  DndContext, KeyboardSensor, PointerSensor, closestCenter, useSensor, useSensors, type DragEndEvent,
} from "@dnd-kit/core";
import { SortableContext, arrayMove, horizontalListSortingStrategy, sortableKeyboardCoordinates, useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";

const STORAGE_KEY = "fh-backoffice-nav-order";

export interface NavTab {
  href: string;
  label: string;
  icon?: (p: { className?: string }) => React.JSX.Element;
  /** Dropdown children: never draggable out of the group; drag-reorder applies to the parent only. */
  children?: NavTab[];
}

/** Parent tab with a dropdown. Parent label click goes to the parent route; the chevron opens the dropdown. */
function DropdownTab({ tab, on, isActive, pathname }: { tab: NavTab; on: boolean; isActive: (href: string) => boolean; pathname: string }) {
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const tile = useRef<HTMLDivElement>(null);
  const menu = useRef<HTMLDivElement>(null);
  const [pos, setPos] = useState<{ left: number; top: number; width: number } | null>(null);
  const Icon = tab.icon;
  const base = "relative flex min-w-[76px] shrink-0 flex-col items-center justify-center gap-1 rounded-none px-3 py-2 text-[11px] font-medium uppercase tracking-[0.06em] whitespace-nowrap transition-colors";
  useEffect(() => { setOpen(false); }, [pathname]);
  // The menu used to be an absolutely-positioned div inside the tab bar's
  // overflow-x-auto scroller: a non-visible overflow on one axis forces the
  // other axis to auto, so the menu below the bar was clipped to the
  // scroller's height and never painted — expanded in state, invisible on
  // screen, which is exactly the reported "MF Research missing" symptom.
  // It now renders in a fixed-position portal on document.body, measured
  // from the tile, so it always paints below the tile over the page content.
  useEffect(() => {
    if (!open) return;
    const place = () => {
      const r = tile.current?.getBoundingClientRect();
      if (r) setPos({ left: Math.max(8, Math.min(r.left, window.innerWidth - 208)), top: r.bottom + 4, width: Math.max(200, r.width) });
    };
    place();
    window.addEventListener("resize", place);
    window.addEventListener("scroll", place, true);
    const onDoc = (e: MouseEvent) => {
      const t = e.target as Node;
      if (root.current?.contains(t) || menu.current?.contains(t)) return;
      setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(false); };
    document.addEventListener("mousedown", onDoc);
    document.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("resize", place);
      window.removeEventListener("scroll", place, true);
      document.removeEventListener("mousedown", onDoc);
      document.removeEventListener("keydown", onKey);
    };
  }, [open ]);
  const moveFocus = (dir: 1 | -1) => {
    const links = Array.from(menu.current?.querySelectorAll<HTMLElement>("a[data-child]") ?? []);
    const idx = links.indexOf(document.activeElement as HTMLElement);
    const next = links[(idx + dir + links.length) % links.length];
    next?.focus();
  };
  return (
    <div ref={root} className="relative shrink-0" onKeyDown={(e) => {
      if (e.key === "ArrowDown") { e.preventDefault(); if (!open) setOpen(true); else moveFocus(1); }
      if (e.key === "ArrowUp") { e.preventDefault(); if (open) moveFocus(-1); }
    }}>
      <div ref={tile} className={`flex items-stretch rounded-none ${on ? "bg-terminal-accentBg text-terminal-accent shadow-[inset_0_-2px_0_var(--terminal-accent)]" : "text-terminal-primary hover:bg-terminal-accentBg"}`}>
        <Link href={tab.href} aria-current={on ? "page" : undefined} data-active={on || undefined} className={`${base} pr-1`}>
          {Icon && <Icon className="h-6 w-6" />}
          {tab.label}
        </Link>
        <button
          type="button" aria-haspopup="true" aria-expanded={open} aria-label={`Show ${tab.label} pages`}
          onClick={() => setOpen((o) => !o)}
          onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); setOpen((o) => !o); } }}
          className="px-1.5 rounded-r-lg hover:bg-terminal-accentBg"
        >
          <span aria-hidden>{open ? "▴" : "▾"}</span>
        </button>
      </div>
      {open && pos && createPortal(
        <div ref={menu} role="menu" style={{ position: "fixed", left: pos.left, top: pos.top, width: pos.width, zIndex: 100 }}
          className="rounded-none border border-terminal-border bg-terminal-bg p-1 shadow-xl">
          {(tab.children ?? []).map((c) => {
            // Fund Screener's href is a prefix of every sibling: only the most specific match is current.
            const active = isActive(c.href) && !tab.children!.some((o) => o.href.length > c.href.length && isActive(o.href));
            return (
              <Link
                key={c.href} href={c.href} data-child role="menuitem" aria-current={active ? "page" : undefined}
                onClick={() => setOpen(false)}
                className={`block rounded px-3 py-2 text-[13px] font-medium ${active ? "bg-terminal-accent text-terminal-bg" : "text-terminal-primary hover:bg-terminal-accentBg"}`}
              >
                {c.label}
              </Link>
            );
          })}
        </div>,
        document.body,
      )}
    </div>
  );
}

function readOrder(): string[] {
  try {
    const v = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? "[]");
    return Array.isArray(v) ? v.filter((x) => typeof x === "string") : [];
  } catch {
    return [];
  }
}

function SortableTab({ tab, on, editing }: { tab: NavTab; on: boolean; editing: boolean }) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({ id: tab.href, disabled: !editing });
  const Icon = tab.icon;
  const base = "relative flex min-w-[76px] shrink-0 flex-col items-center justify-center gap-1 rounded-none px-3 py-2 text-[11px] font-medium uppercase tracking-[0.06em] whitespace-nowrap transition-colors";
  const style = { transform: CSS.Transform.toString(transform), transition, touchAction: editing ? "none" : undefined } as const;
  const body = (
    <>
      {Icon && <Icon className="h-6 w-6" />}
      {tab.label}
    </>
  );
  if (editing) {
    return (
      <div
        ref={setNodeRef} style={style} {...attributes} {...listeners}
        className={`${base} cursor-grab select-none border border-dashed border-terminal-accent bg-terminal-accentBg text-terminal-accent ${isDragging ? "z-10 shadow-lg" : ""}`}
      >
        {body}
      </div>
    );
  }
  return (
    <Link
      ref={setNodeRef} style={style} href={tab.href} aria-current={on ? "page" : undefined} data-active={on || undefined}
      className={`${base} ${on ? "bg-terminal-accentBg text-terminal-accent shadow-[inset_0_-2px_0_var(--terminal-accent)]" : "text-terminal-primary hover:bg-terminal-accentBg"}`}
    >
      {body}
    </Link>
  );
}

/** Lightning-style object tabs. The pencil at the end switches to edit mode, where tabs can be dragged into the
 *  order you want; the order is remembered in this browser. */
export default function NavTabs({ items, pathname, isActive }: { items: NavTab[]; pathname: string; isActive: (href: string) => boolean }) {
  const [saved, setSaved] = useState<string[]>([]);
  const [editing, setEditing] = useState(false);
  const scroller = useRef<HTMLDivElement>(null);
  useEffect(() => {
    setSaved(readOrder());
  }, []);

  const ordered = useMemo(() => {
    // Merge a saved order with the canonical list so newly shipped tabs (e.g. Trade)
    // appear next to their neighbours in NAV_ITEMS instead of vanishing past Settings.
    if (!saved.length) return items;
    const byHref = new Map(items.map((i) => [i.href, i]));
    const out: NavTab[] = [];
    const used = new Set<string>();
    for (const href of saved) {
      const tab = byHref.get(href);
      if (!tab || used.has(href)) continue;
      out.push(tab);
      used.add(href);
    }
    // Insert any tab missing from the saved order after the nearest prior canonical neighbour.
    items.forEach((tab, idx) => {
      if (used.has(tab.href)) return;
      let insertAt = out.length;
      for (let i = idx - 1; i >= 0; i--) {
        const prev = items[i].href;
        const at = out.findIndex((t) => t.href === prev);
        if (at >= 0) {
          insertAt = at + 1;
          break;
        }
      }
      out.splice(insertAt, 0, tab);
      used.add(tab.href);
    });
    return out;
  }, [items, saved]);

  // Bring the active tab into view only when the route changes. Doing this on every render (the clock re-renders
  // the header each second) kept snapping the bar back after the user scrolled it.
  useEffect(() => {
    scroller.current?.querySelector<HTMLElement>("[data-active]")?.scrollIntoView({ inline: "nearest", block: "nearest" });
  }, [pathname]);

  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 6 } }),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }),
  );
  const persist = (hrefs: string[]) => {
    setSaved(hrefs);
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(hrefs)); } catch { /* private mode: order lasts for this visit */ }
  };
  const onDragEnd = ({ active, over }: DragEndEvent) => {
    if (!over || active.id === over.id) return;
    const hrefs = ordered.map((t) => t.href);
    persist(arrayMove(hrefs, hrefs.indexOf(String(active.id)), hrefs.indexOf(String(over.id))));
  };
  const btn = "flex min-w-[64px] shrink-0 flex-col items-center justify-center gap-1 rounded-none px-3 py-2 text-[11px] font-medium uppercase tracking-[0.06em] hover:bg-terminal-accentBg";

  return (
    <>
      <div ref={scroller} className="flex min-w-0 flex-1 gap-1 overflow-x-auto overscroll-x-contain">
        <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={onDragEnd}>
          <SortableContext items={ordered.map((t) => t.href)} strategy={horizontalListSortingStrategy}>
            {ordered.map((t) => (t.children?.length && !editing
              ? <DropdownTab key={t.href} tab={t} on={isActive(t.href) || t.children.some((c) => isActive(c.href))} isActive={isActive} pathname={pathname} />
              : <SortableTab key={t.href} tab={t} on={isActive(t.href)} editing={editing} />))}
          </SortableContext>
        </DndContext>
      </div>
      {editing && (
        <button type="button" onClick={() => persist([])} className={`${btn} text-terminal-secondary`}>
          <svg className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" d="M4 4v6h6M20 20v-6h-6M5.6 15A8 8 0 0018.4 9M18.4 9L20 10M5.6 15L4 14" /></svg>
          Reset
        </button>
      )}
      <button
        type="button" onClick={() => setEditing((e) => !e)} aria-pressed={editing}
        aria-label={editing ? "Done reordering tabs" : "Reorder tabs"} title={editing ? "Done" : "Reorder tabs"}
        className={`${btn} ${editing ? "bg-terminal-accent text-terminal-bg hover:opacity-90" : "text-terminal-primary"}`}
      >
        {editing ? (
          <>
            <svg className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth={2.4} viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" /></svg>
            Done
          </>
        ) : (
          <>
          <svg className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" d="M16.862 4.487l1.687-1.688a1.875 1.875 0 112.652 2.652L10.582 16.07a4.5 4.5 0 01-1.897 1.13L6 18l.8-2.685a4.5 4.5 0 011.13-1.897l8.932-8.931zM19.5 14v4.5a2.25 2.25 0 01-2.25 2.25H5.25A2.25 2.25 0 013 18.75V7.5a2.25 2.25 0 012.25-2.25H10" /></svg>
          Edit
          </>
        )}
      </button>
    </>
  );
}

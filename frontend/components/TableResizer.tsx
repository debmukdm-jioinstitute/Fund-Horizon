"use client";

import { useEffect } from "react";

const EDGE = 7; // px from a header cell's right edge that grabs the column border
const MIN_W = 48;

type Drag = { th: HTMLTableCellElement; table: HTMLTableElement; x0: number; w0: number; tw0: number };

const resizable = (el: EventTarget | null): HTMLTableCellElement | null => {
  const th = (el as HTMLElement | null)?.closest?.("th") as HTMLTableCellElement | null;
  if (!th || th.colSpan > 1 || th.closest("[data-no-resize]")) return null;
  return th.closest("table") ? th : null;
};
const onEdge = (th: HTMLTableCellElement, x: number) => {
  const r = th.getBoundingClientRect();
  return x <= r.right && x >= r.right - EDGE;
};
// Fixed layout takes column widths from the header row, so pin every header cell to its current width once.
const freeze = (table: HTMLTableElement, row: HTMLTableRowElement) => {
  if (table.dataset.fhResized) return;
  const cells = Array.from(row.cells);
  const widths = cells.map((c) => c.getBoundingClientRect().width);
  cells.forEach((c, i) => { c.style.width = `${widths[i]}px`; });
  table.style.tableLayout = "fixed";
  table.style.maxWidth = "none";
  table.style.width = `${widths.reduce((a, b) => a + b, 0)}px`;
  table.dataset.fhResized = "1";
};
const reset = (table: HTMLTableElement) => {
  table.querySelectorAll<HTMLElement>("th").forEach((c) => { c.style.width = ""; });
  table.style.tableLayout = table.style.maxWidth = table.style.width = "";
  delete table.dataset.fhResized;
};

/** Every table header gets drag-to-resize columns (mouse): drag a column border, double-click it to restore. Opt out with data-no-resize. */
export default function TableResizer() {
  useEffect(() => {
    let drag: Drag | null = null;
    let hover: HTMLTableCellElement | null = null;

    const setHover = (th: HTMLTableCellElement | null) => {
      if (hover && hover !== th) hover.style.cursor = "";
      if (th) th.style.cursor = "col-resize";
      hover = th;
    };
    const move = (e: PointerEvent) => {
      if (drag) {
        const w = Math.max(MIN_W, drag.w0 + e.clientX - drag.x0);
        drag.th.style.width = `${w}px`;
        drag.table.style.width = `${drag.tw0 + w - drag.w0}px`;
        return;
      }
      if (e.pointerType !== "mouse") return;
      const th = resizable(e.target);
      setHover(th && onEdge(th, e.clientX) ? th : null);
    };
    const down = (e: PointerEvent) => {
      if (e.pointerType !== "mouse" || e.button !== 0) return;
      const th = resizable(e.target);
      if (!th || !onEdge(th, e.clientX)) return;
      const table = th.closest("table") as HTMLTableElement;
      freeze(table, th.parentElement as HTMLTableRowElement);
      drag = { th, table, x0: e.clientX, w0: th.getBoundingClientRect().width, tw0: table.getBoundingClientRect().width };
      document.body.style.userSelect = "none";
      document.body.style.cursor = "col-resize";
      e.preventDefault();
    };
    const up = () => {
      if (!drag) return;
      drag = null;
      document.body.style.userSelect = document.body.style.cursor = "";
    };
    const dbl = (e: MouseEvent) => {
      const th = resizable(e.target);
      if (th && onEdge(th, e.clientX)) reset(th.closest("table") as HTMLTableElement);
    };

    document.addEventListener("pointermove", move);
    document.addEventListener("pointerdown", down);
    document.addEventListener("pointerup", up);
    document.addEventListener("pointercancel", up);
    document.addEventListener("dblclick", dbl);
    return () => {
      document.removeEventListener("pointermove", move);
      document.removeEventListener("pointerdown", down);
      document.removeEventListener("pointerup", up);
      document.removeEventListener("pointercancel", up);
      document.removeEventListener("dblclick", dbl);
    };
  }, []);
  return null;
}

"use client";

import { useEffect } from "react";

/** Small bordered cards (stat tiles, info boxes) tilt too; big panels, tables, forms, charts and pop-up hosts never do. */
function autoTilt(n: Element | null): HTMLElement | null {
  const c = n?.closest<HTMLElement>('main [class~="border"][class*="rounded"]');
  if (!c || c.classList.contains("fixed")) return null;
  const r = c.getBoundingClientRect();
  if (r.width > 700 || r.height > 220 || c.querySelector("table,input,select,textarea,svg.recharts-surface,[role=listbox],[role=menu]")) return null;
  c.setAttribute("data-tilt", "");
  return c;
}

/** Pointer tilt + glare for any element with data-tilt (Apple-style depth in the browser). Mouse/pen only, never touch. */
export default function MotionFx() {
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let el: HTMLElement | null = null;
    const reset = () => { if (el) { el.style.setProperty("--rx", "0deg"); el.style.setProperty("--ry", "0deg"); el.removeAttribute("data-tilting"); } el = null; };
    const move = (e: PointerEvent) => {
      if (e.pointerType === "touch") return;
      const t = (e.target as Element | null)?.closest<HTMLElement>("[data-tilt]") ?? autoTilt(e.target as Element | null);
      if (t !== el) { reset(); el = t; }
      if (!t) return;
      const r = t.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
      t.setAttribute("data-tilting", "");
      t.style.setProperty("--ry", `${(x - 0.5) * 8}deg`);
      t.style.setProperty("--rx", `${(0.5 - y) * 8}deg`);
      t.style.setProperty("--gx", `${x * 100}%`);
      t.style.setProperty("--gy", `${y * 100}%`);
    };
    document.addEventListener("pointermove", move, { passive: true });
    document.addEventListener("pointerleave", reset);
    return () => { document.removeEventListener("pointermove", move); document.removeEventListener("pointerleave", reset); };
  }, []);
  return null;
}

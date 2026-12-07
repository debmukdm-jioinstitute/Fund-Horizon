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
      t.style.setProperty("--ry", `${(x - 0.5) * 12}deg`);
      t.style.setProperty("--rx", `${(0.5 - y) * 12}deg`);
      t.style.setProperty("--gx", `${x * 100}%`);
      t.style.setProperty("--gy", `${y * 100}%`);
    };
    // Click pulse at the pointer on anything interactive.
    const pulse = (e: PointerEvent) => {
      if (!(e.target as Element | null)?.closest("a,button,[role=tab],[role=option],[role=menuitem],summary,label,select,input")) return;
      const d = document.createElement("span");
      d.className = "fh-pulse"; d.style.left = `${e.clientX}px`; d.style.top = `${e.clientY}px`;
      document.body.appendChild(d); setTimeout(() => d.remove(), 600);
    };
    // Scroll reveal: blocks that start below the fold fade up when they arrive. Anything already visible is left alone.
    const seen = new WeakSet<Element>();
    const io = new IntersectionObserver((es) => es.forEach((en) => { if (en.isIntersecting) { en.target.classList.add("fh-in"); io.unobserve(en.target); } }), { threshold: 0.08 });
    const scan = () => document.querySelectorAll('main section, main [class~="terminal-panel"], main [class~="border"][class*="rounded"]').forEach((n) => {
      if (seen.has(n) || n.closest(".fixed, .fh-landing") || n.hasAttribute("data-tilt")) return;
      seen.add(n);
      if (n.getBoundingClientRect().top > window.innerHeight) { n.classList.add("fh-reveal"); io.observe(n); }
    });
    let raf = 0;
    const mo = new MutationObserver(() => { cancelAnimationFrame(raf); raf = requestAnimationFrame(scan); });
    mo.observe(document.body, { childList: true, subtree: true });
    scan();
    document.addEventListener("pointerdown", pulse, { passive: true });
    document.addEventListener("pointermove", move, { passive: true });
    document.addEventListener("pointerleave", reset);
    return () => { mo.disconnect(); io.disconnect(); document.removeEventListener("pointerdown", pulse); document.removeEventListener("pointermove", move); document.removeEventListener("pointerleave", reset); };
  }, []);
  return null;
}

"use client";

import { useEffect } from "react";

// Site-wide: loops every visible, empty text field's placeholder as a typewriter
// (type → hold → erase). Idle when focused/filled/offscreen. Off for reduced-motion and e2e.
const TYPES = new Set(["text", "search", "email", "tel", "url", ""]);
const TYPE_MS = 55, ERASE_MS = 25, HOLD_MS = 1800, GAP_MS = 400, MIN_LEN = 8;

type St = { full: string; shown: string; n: number; dir: 1 | -1; wait: number };

export default function PlaceholderTyper() {
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches || navigator.webdriver) return;
    const st = new WeakMap<HTMLInputElement | HTMLTextAreaElement, St>();
    const live = new Set<HTMLInputElement | HTMLTextAreaElement>();

    const restore = (el: HTMLInputElement | HTMLTextAreaElement, s: St) => {
      if (el.placeholder !== s.full) el.placeholder = s.full;
      s.shown = s.full; s.n = s.full.length; s.dir = -1; s.wait = HOLD_MS;
    };

    const scan = () => {
      document.querySelectorAll<HTMLInputElement | HTMLTextAreaElement>("input[placeholder],textarea[placeholder]").forEach((el) => {
        if (live.has(el)) return;
        if (el instanceof HTMLInputElement && !TYPES.has(el.type)) return;
        if (el.placeholder.length < MIN_LEN || el.dataset.noAnim !== undefined) return;
        if (!el.hasAttribute("aria-label") && !el.labels?.length) el.setAttribute("aria-label", el.placeholder);
        st.set(el, { full: el.placeholder, shown: el.placeholder, n: el.placeholder.length, dir: -1, wait: HOLD_MS });
        live.add(el);
      });
    };

    let last = performance.now();
    const tick = () => {
      const now = performance.now(), dt = now - last; last = now;
      live.forEach((el) => {
        const s = st.get(el)!;
        if (!el.isConnected) { live.delete(el); return; }
        // React changed the placeholder itself → adopt it as the new full text.
        if (el.placeholder !== s.shown) { s.full = el.placeholder; s.shown = el.placeholder; s.n = s.full.length; s.wait = HOLD_MS; }
        const r = el.getBoundingClientRect();
        const active = r.width > 0 && r.bottom > 0 && r.top < innerHeight && !el.value && document.activeElement !== el;
        if (!active) { if (s.shown !== s.full) restore(el, s); return; }
        s.wait -= dt;
        if (s.wait > 0) return;
        s.n += s.dir;
        if (s.n >= s.full.length) { s.n = s.full.length; s.dir = -1; s.wait = HOLD_MS; }
        else if (s.n <= 1) { s.n = 1; s.dir = 1; s.wait = GAP_MS; }
        else s.wait = s.dir === 1 ? TYPE_MS : ERASE_MS;
        s.shown = s.full.slice(0, s.n);
        el.placeholder = s.shown;
      });
    };

    scan();
    const t = setInterval(tick, 30);
    const sc = setInterval(scan, 1000);
    return () => {
      clearInterval(t); clearInterval(sc);
      live.forEach((el) => { const s = st.get(el); if (s) el.placeholder = s.full; });
    };
  }, []);
  return null;
}

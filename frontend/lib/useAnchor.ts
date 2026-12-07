import { useLayoutEffect, useRef, useState, type CSSProperties } from "react";

/** Fixed-position style that keeps a body-portalled dropdown under `ref`. In-flow, form fields below the dropdown painted over it. */
export function useAnchor<T extends HTMLElement>(show: boolean) {
  const ref = useRef<T>(null);
  const [style, setStyle] = useState<CSSProperties | null>(null);
  useLayoutEffect(() => {
    if (!show) return;
    const place = () => { const r = ref.current?.getBoundingClientRect(); if (r) setStyle({ position: "fixed", left: r.left, top: r.bottom + 6, width: r.width }); };
    place();
    window.addEventListener("resize", place); window.addEventListener("scroll", place, true);
    return () => { window.removeEventListener("resize", place); window.removeEventListener("scroll", place, true); };
  }, [show]);
  return { ref, style };
}

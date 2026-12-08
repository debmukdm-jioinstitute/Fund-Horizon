"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useBack } from "@/components/BackBar";
import { parentPath, sectionHome } from "@/lib/nav";

const BTN = "flex min-h-[48px] flex-1 items-center justify-center gap-2 text-[15px] font-semibold text-terminal-accent active:bg-terminal-accentBg";

/** Back / Home bar for phones and tablets on every inner page. Desktop keeps the browser's own buttons. */
export default function MobileNav() {
  const path = usePathname();
  const back = useBack(parentPath(path));
  // The landing page needs no Back; client risk-profile links are a closed flow with their own controls.
  if (path === "/" || path.startsWith("/risk-profile")) return null;
  const home = sectionHome(path);
  return (
    <>
      <div aria-hidden className="h-[calc(49px+env(safe-area-inset-bottom))] shrink-0 lg:hidden print:hidden" />
      <nav aria-label="Page navigation" className="fixed inset-x-0 bottom-0 z-30 flex divide-x divide-terminal-border border-t border-terminal-border bg-terminal-bg pb-[env(safe-area-inset-bottom)] lg:hidden print:hidden">
        <button type="button" onClick={back} className={BTN}><span aria-hidden>←</span> Back</button>
        <Link href={home} aria-current={path === home ? "page" : undefined} className={BTN}><span aria-hidden>⌂</span> Home</Link>
      </nav>
    </>
  );
}

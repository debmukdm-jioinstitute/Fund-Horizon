"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import Logo from "@/components/Logo";
import NavTabs from "@/components/backoffice/NavTabs";
import { NAV_ITEMS, canAccessPage } from "@/components/backoffice/navItems";
import CommandPalette from "@/components/crm/CommandPalette";
import EmailDialog from "@/components/crm/EmailDialog";
import { useAuth } from "@/components/AuthContext";
import { useTheme } from "@/components/terminal/ThemeContext";
import DropdownClose from "@/components/DropdownClose";

export default function BackofficeLayout({ children }: { children: React.ReactNode }) {
  const { customer, loading, logout } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const { theme, toggleTheme } = useTheme();

  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [emailOpen, setEmailOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const [istTime, setIstTime] = useState("");

  // Maintain Live IST Clock
  useEffect(() => {
    function updateClock() {
      const now = new Date();
      const formatted = new Intl.DateTimeFormat("en-IN", {
        timeZone: "Asia/Kolkata",
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
        hour12: false,
      }).format(now);
      setIstTime(`${formatted} IST`);
    }
    updateClock();
    const interval = setInterval(updateClock, 1000);
    return () => clearInterval(interval);
  }, []);

  // Global Keyboard Shortcut (cmd+k or /) for Quick Search
  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if ((e.key === "k" && (e.metaKey || e.ctrlKey)) || (e.key === "/" && document.activeElement?.tagName !== "INPUT")) {
        e.preventDefault();
        setSearchOpen((prev) => !prev);
      } else if (e.key === "Escape") {
        setSearchOpen(false);
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  const isRiskProfiling = pathname === "/backoffice/risk-profiling" || pathname === "/backoffice/risk-profiling/";

  useEffect(() => {
    if (isRiskProfiling) return;
    if (!loading) {
      if (!customer) {
        router.replace("/login");
      } else if (!customer.is_staff) {
        router.replace("/login");
      }
    }
  }, [customer, loading, router, isRiskProfiling]);

  const allowed = !customer || canAccessPage(customer.pages, customer.role, pathname);
  const navItems = customer ? NAV_ITEMS.filter((i) => canAccessPage(customer.pages, customer.role, i.href.split("?")[0])) : NAV_ITEMS;
  // App Launcher + Command Palette: flatten dropdown children (group = parent label) without adding a top-level tab.
  // canAccessPage prefix rule: parent allowed ⇒ child allowed (path starts with parent + "/"); parent denied ⇒
  // the parent is filtered out above, so its children never appear. Verified in code; staff login not available here.
  const flatNavItems = navItems.flatMap((i) => (i.children?.length ? [i, ...i.children.map((c) => ({ ...c, icon: c.icon ?? i.icon, group: i.label }))] : [i]));
  useEffect(() => {
    if (!isRiskProfiling && !loading && customer && !allowed && navItems[0]) router.replace(navItems[0].href);
  }, [isRiskProfiling, loading, customer, allowed, navItems, router]);

  if (isRiskProfiling) {
    return <>{children}</>;
  }

  // Staff with no allowed nav item at all used to still see the page content
  // (the redirect above only fires when navItems[0] exists). Deny instead.
  if (!loading && customer && customer.is_staff && !allowed && navItems.length === 0) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-terminal-bg text-terminal-secondary">
        <p className="text-[13px] font-medium">You don&apos;t have access to this page. Ask an admin to update your page access.</p>
      </div>
    );
  }

  if (loading || !customer || !customer.is_staff) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-terminal-bg text-terminal-secondary">
        <div className="flex items-center gap-2.5 text-[13px] font-medium">
          <svg className="animate-spin h-4 w-4 text-terminal-accent" viewBox="0 0 24 24" fill="none">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
          </svg>
          Verifying terminal authentication credentials…
        </div>
      </div>
    );
  }

  const isActive = (href: string) => {
    const base = href.split("?")[0];
    return base === "/backoffice" ? pathname === base : pathname === base || pathname.startsWith(`${base}/`);
  };
  const initials = (customer.name || customer.email || "?").split(/\s+/).map((w) => w[0]).slice(0, 2).join("").toUpperCase();
  const iconBtn = "h-8 w-8 rounded flex items-center justify-center text-terminal-secondary hover:bg-terminal-surface transition-colors";

  return (
    <div className="sf min-h-screen flex flex-col bg-terminal-surface text-terminal-primary">
      {/* Lightning global header */}
      <header className="sticky top-0 z-40 bg-terminal-bg border-b border-terminal-border select-none">
        <div className="h-[52px] px-3 flex items-center gap-3">
          <button type="button" onClick={() => setMobileDrawerOpen(true)} aria-label="Open app launcher" title="App Launcher" className={iconBtn}>
            <svg className="w-5 h-5" viewBox="0 0 24 24" fill="currentColor">
              {[5, 12, 19].flatMap((x) => [5, 12, 19].map((y) => <circle key={`${x}-${y}`} cx={x} cy={y} r={1.8} />))}
            </svg>
          </button>
          <span className="hidden sm:block shrink-0"><Logo size="sm" showSubtitle={false} href="/backoffice" /></span>

          <button
            type="button"
            onClick={() => setSearchOpen(true)}
            className="mx-auto flex h-8 min-w-0 flex-1 max-w-xl items-center gap-2 border border-terminal-border bg-terminal-surface px-2.5 text-[13px] text-terminal-secondary hover:border-terminal-accent transition-colors"
          >
            <svg className="w-4 h-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
            <span className="truncate">Search customers, leads, households and modules…</span>
            <kbd className="ml-auto hidden sm:inline text-[10px] px-1 bg-terminal-bg border border-terminal-border rounded">⌘K</kbd>
          </button>

          <div className="flex items-center gap-1 shrink-0">
            <Link href="/backoffice/learn/process-note" aria-label="Process Note" title="Process Note" className={`${iconBtn} gap-1.5 border border-terminal-border bg-terminal-accentBg px-2 text-[12px] font-medium text-terminal-accent hover:border-terminal-accent hover:bg-terminal-accentBg sm:w-auto`}>
              <svg className="w-4 h-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
              </svg>
              <span className="hidden sm:inline">Process Note</span>
            </Link>
            {istTime && <span className="mr-2 hidden lg:inline font-mono text-[11px] uppercase tracking-[0.08em] text-terminal-secondary tabular-nums">{istTime}</span>}
            {customer.role !== "compliance" && (
              <button type="button" onClick={() => setEmailOpen(true)} aria-label="Email a client" title="Email a client" className={iconBtn}>
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M3 8l9 6 9-6M5 5h14a2 2 0 012 2v10a2 2 0 01-2 2H5a2 2 0 01-2-2V7a2 2 0 012-2z" /></svg>
              </button>
            )}
            <button type="button" onClick={toggleTheme} aria-label="Toggle theme" title={`Switch to ${theme === "dark" ? "Light" : "Dark"} theme`} className={iconBtn}>
              {theme === "dark" ? (
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z" /></svg>
              ) : (
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z" /></svg>
              )}
            </button>
            <div className="relative">
              <button type="button" onClick={() => setUserMenuOpen((o) => !o)} aria-label="User menu" aria-expanded={userMenuOpen} className="ml-1 h-8 w-8 rounded-full border border-terminal-border bg-terminal-accentBg text-terminal-accent text-[12px] font-semibold flex items-center justify-center">
                {initials}
              </button>
              {userMenuOpen && (
                <div className="absolute right-0 top-10 z-50 w-64 rounded border border-terminal-border bg-terminal-bg shadow-lg">
                  <DropdownClose onClose={() => setUserMenuOpen(false)} />
                  <div className="p-3 border-b border-terminal-border">
                    <div className="text-[13px] font-semibold truncate">{customer.name || customer.email}</div>
                    <div className="text-[12px] text-terminal-secondary truncate">{customer.email}</div>
                    <span className="mt-1 inline-block rounded bg-terminal-accentBg px-1.5 py-0.5 text-[10px] font-semibold uppercase text-terminal-accent">{customer.role}</span>
                  </div>
                  <button
                    type="button"
                    onClick={async () => { await logout(); router.replace("/login"); }}
                    className="w-full px-3 py-2 text-left text-[13px] text-terminal-negative hover:bg-terminal-surface"
                  >
                    Log Out
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Lightning navigation bar: app name + object tabs */}
        <nav aria-label="Terminal Navigation" className="flex items-stretch gap-1 border-b border-terminal-border bg-terminal-bg p-1.5 ">
          <Link href="/" aria-label="Fund Horizon home" title="Fund Horizon home" className="my-auto mr-1 flex h-11 w-11 shrink-0 items-center justify-center border border-terminal-border text-terminal-accent hover:bg-terminal-accentBg">
            <svg className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24"><path d="M3 11l9-8 9 8" /><path d="M5 10v10h14V10" /><path d="M10 20v-5h4v5" /></svg>
          </Link>
          <span aria-hidden className="my-2 w-px shrink-0 bg-terminal-border" />
          <NavTabs items={navItems} pathname={pathname} isActive={isActive} />
        </nav>
      </header>

      {/* App launcher */}
      {mobileDrawerOpen && (
        <div role="dialog" aria-modal="true" aria-label="App Launcher" className="fixed inset-0 z-50 flex items-start justify-center bg-black/40 p-4 pt-16" onClick={() => setMobileDrawerOpen(false)}>
          <div className="w-full max-w-3xl max-h-[80vh] overflow-y-auto rounded bg-terminal-bg shadow-xl" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between border-b border-terminal-border px-5 py-3">
              <h2 className="text-[16px] font-semibold">App Launcher</h2>
              <button type="button" onClick={() => setMobileDrawerOpen(false)} aria-label="Close" className={iconBtn}>
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" /></svg>
              </button>
            </div>
            <div className="grid grid-cols-1 gap-2 p-4 sm:grid-cols-2 lg:grid-cols-3">
              {flatNavItems.map((item) => {
                const Icon = item.icon;
                return (
                  <Link key={item.href} href={item.href} onClick={() => setMobileDrawerOpen(false)} className="flex items-start gap-3 rounded border border-terminal-border p-3 hover:border-terminal-accent hover:bg-terminal-accentBg">
                    <span className="flex h-9 w-9 shrink-0 items-center justify-center bg-terminal-accentBg text-terminal-accent"><Icon className="w-5 h-5" /></span>
                    <span className="min-w-0">
                      <span className="block text-[13px] font-semibold text-terminal-accent">{item.label}{"group" in item && item.group ? <span className="ml-1.5 text-[11px] font-normal text-terminal-secondary">· {String(item.group)}</span> : null}</span>
                      <span className="block text-[12px] text-terminal-secondary line-clamp-2">{item.description}</span>
                    </span>
                  </Link>
                );
              })}
            </div>
          </div>
        </div>
      )}

      <main className="flex-1 p-3 sm:p-4 md:p-5">
        <div className="w-full">{allowed ? <Suspense fallback={null}>{children}</Suspense> : null}</div>
      </main>

      <CommandPalette open={searchOpen} onClose={() => setSearchOpen(false)} modules={flatNavItems} />
      {emailOpen && <EmailDialog onClose={() => setEmailOpen(false)} />}
    </div>
  );
}

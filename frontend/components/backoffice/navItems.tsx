import React from "react";

export interface NavItem {
  href: string;
  label: string;
  description: string;
  badge?: string;
  icon: (props: { className?: string }) => React.JSX.Element;
  /** Dropdown children: rendered under the parent tab, never as top-level tabs. */
  children?: NavItem[];
}

export const NAV_ITEMS: NavItem[] = [
  {
    href: "/backoffice",
    label: "Overview",
    description: "Key market indicators, benchmark index levels, and macro rates",
    icon: (p) => (
      <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M4 5a1 1 0 011-1h5a1 1 0 011 1v5a1 1 0 01-1 1H5a1 1 0 01-1-1V5zm9 0a1 1 0 011-1h5a1 1 0 011 1v5a1 1 0 01-1 1h-5a1 1 0 01-1-1V5zM4 14a1 1 0 011-1h5a1 1 0 011 1v5a1 1 0 01-1 1H5a1 1 0 01-1-1v-5zm9 0a1 1 0 011-1h5a1 1 0 011 1v5a1 1 0 01-1 1h-5a1 1 0 01-1-1v-5z" />
      </svg>
    ),
  },
  {
    href: "/backoffice/service-desk",
    label: "Service desk",
    description: "Log incoming service queries by voice or typing, track completed work and monthly report deadlines",
    icon: (p) => (
      <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
      </svg>
    ),
  },
  {
    href: "/backoffice/pms",
    label: "PMS tracker",
    description: "Portfolio management strategies, APMI performance, and high-water mark",
    icon: (p) => (
      <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z" />
      </svg>
    ),
  },
  {
    href: "/backoffice/mutual-funds",
    label: "Mutual funds",
    description: "AMFI scheme registry, daily NAV series, AUM, and return quartiles",
    children: [
      {
        href: "/backoffice/mutual-funds",
        label: "Fund Screener",
        description: "Filter mutual funds by returns, risk, expense ratio and FH checklist score",
        icon: (p) => (
          <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
          </svg>
        ),
      },
      {
        href: "/backoffice/mutual-funds/performance",
        label: "Fund Performance",
        description: "Trailing, annual, monthly and point-to-point returns, comparisons, consistent and best performers",
        icon: (p) => (
          <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M3 17l6-6 4 4 8-8M14 7h7v7" />
          </svg>
        ),
      },
      {
        href: "/backoffice/mutual-funds/tools",
        label: "Fund Tools",
        description: "SIP, STP and SWP simulators, rolling returns, overlap, drawdown, benchmark returns and rankings",
        icon: (p) => (
          <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M10.3 4.3a1.7 1.7 0 013.4 0 1.7 1.7 0 002.5 1l.3-.2a1.7 1.7 0 012.3 2.3l-.2.3a1.7 1.7 0 001 2.5 1.7 1.7 0 010 3.4 1.7 1.7 0 00-1 2.5l.2.3a1.7 1.7 0 01-2.3 2.3l-.3-.2a1.7 1.7 0 00-2.5 1 1.7 1.7 0 01-3.4 0 1.7 1.7 0 00-2.5-1l-.3.2a1.7 1.7 0 01-2.3-2.3l.2-.3a1.7 1.7 0 00-1-2.5 1.7 1.7 0 010-3.4 1.7 1.7 0 001-2.5l-.2-.3a1.7 1.7 0 012.3-2.3l.3.2a1.7 1.7 0 002.5-1z M12 15a3 3 0 100-6 3 3 0 000 6z" />
          </svg>
        ),
      },
      {
        href: "/backoffice/mutual-funds/category-returns",
        label: "Category Returns",
        description: "Average, max, min and median return of every fund category, with PDF and Excel",
        icon: (p) => (
          <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M4 20V10m6 10V4m6 16v-7m4 7H2" />
          </svg>
        ),
      },
      {
        href: "/backoffice/mutual-funds/proposal",
        label: "Investment Proposal",
        description: "Lumpsum proposal for a client: suggested schemes, expected value, returns, allocation and PDF",
        icon: (p) => (
          <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M9 12h6m-6 4h6M7 4h7l5 5v11a1 1 0 01-1 1H7a1 1 0 01-1-1V5a1 1 0 011-1z" />
          </svg>
        ),
      },
      {
        href: "/backoffice/mutual-funds/research",
        label: "MF Research",
        description: "Quartile, capture, manager and shortlist research workspace",
        icon: (p) => (
          <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
        ),
      },
    ],
    icon: (p) => (
      <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
      </svg>
    ),
  },
  {
    href: "/backoffice/equities",
    label: "Equities",
    description: "NSE stocks with live prices and named portfolio baskets",
    icon: (p) => (
      <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M4 20h16M7 20v-6m5 6V9m5 11V4" />
      </svg>
    ),
  },
  {
    href: "/backoffice/crm",
    label: "CRM",
    description: "Households, leads, pipelines, tasks and deadlines",
    icon: (p) => (
      <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M17 20h5v-2a4 4 0 00-3-3.87M9 20H4v-2a4 4 0 013-3.87m6-4.13a4 4 0 100-8 4 4 0 000 8zm6 0a3 3 0 100-6M3 10a3 3 0 106 0" />
      </svg>
    ),
  },
  {
    href: "/backoffice/operations",
    label: "Operations",
    description: "Automated forms repository, CAMS & Carvy automation, in-house form editor, signatures & downloads",
    icon: (p) => (
      <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
      </svg>
    ),
  },
  {
    href: "/backoffice/hrms",
    label: "HRMS",
    description: "Employee directory, automated letters, Indian payroll, payslips & attendance",
    icon: (p) => (
      <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197M13 7a4 4 0 11-8 0 4 4 0 018 0z" />
      </svg>
    ),
  },
  {
    href: "/backoffice/risk-profiling",
    label: "Risk profiling",
    description: "SEBI/AMFI suitability scoring, risk capacity vs tolerance, and asset allocation",
    icon: (p) => (
      <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 6V4m0 2a2 2 0 100 4m0-4a2 2 0 110 4m-6 8a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4m6 6v10m6-2a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4" />
      </svg>
    ),
  },
  {
    href: "/backoffice/learn",
    label: "Academy",
    description: "FH Academy: L.E.A.R.N. lessons, flashcards, quizzes, streaks and a leaderboard for MF, PMS, SIP and asset-allocation training",
    icon: (p) => (
      <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
      </svg>
    ),
    children: [
      {
        href: "/backoffice/learn/process-note",
        label: "Process Note",
        description: "Desktop procedure for the whole backoffice, phase by phase and topic by topic",
        icon: (p) => (
          <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
          </svg>
        ),
      },
    ],
  },
  {
    href: "/backoffice/settings",
    label: "Settings",
    description: "Staff provisioning, RBAC roles, terminal preferences, and watchlists",
    children: [
      {
        href: "/backoffice/settings/lead",
        label: "Lead generation",
        description: "Client intake QR and crossword game lead capture.",
        icon: (p) => (
          <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M4 5a1 1 0 011-1h4a1 1 0 011 1v4a1 1 0 01-1 1H5a1 1 0 01-1-1zM14 5a1 1 0 011-1h4a1 1 0 011 1v4a1 1 0 01-1 1h-4a1 1 0 01-1-1zM4 15a1 1 0 011-1h4a1 1 0 011 1v4a1 1 0 01-1 1H5a1 1 0 01-1-1zM14 15a1 1 0 011-1h4a1 1 0 011 1v4a1 1 0 01-1 1h-4a1 1 0 01-1-1z" />
          </svg>
        ),
      },
      {
        href: "/backoffice/settings/staff",
        label: "Staff & permissions",
        description: "Manage your team and their access.",
        icon: (p) => (
          <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M17 20h5v-2a4 4 0 00-3-3.87M9 20H4v-2a4 4 0 013-3.87m6-4.13a4 4 0 100-8 4 4 0 000 8zm6 0a3 3 0 100-6M3 10a3 3 0 106 0" />
          </svg>
        ),
      },
      {
        href: "/backoffice/settings/ai",
        label: "AI control centre",
        description: "Model selection, provider registry, fallbacks, and runtime parameters.",
        icon: (p) => (
          <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M9.8 3l1.6 4.4L16 9l-4.6 1.6L9.8 15 8.2 10.6 3.6 9l4.6-1.6zM18 14l.8 2.2L21 17l-2.2.8L18 20l-.8-2.2L15 17l2.2-.8z" />
          </svg>
        ),
      },
      {
        href: "/backoffice/settings/recommended",
        label: "FH Recommended",
        description: "Curated shortlist of mutual funds and PMS strategies.",
        icon: (p) => (
          <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M11.48 3.5a.56.56 0 011.04 0l2.13 5.11a.56.56 0 00.48.35l5.52.44c.5.04.7.66.32.99l-4.2 3.6a.56.56 0 00-.18.56l1.28 5.39a.56.56 0 01-.84.61l-4.73-2.89a.56.56 0 00-.58 0l-4.73 2.89a.56.56 0 01-.84-.61l1.28-5.39a.56.56 0 00-.18-.56l-4.2-3.6a.56.56 0 01.32-.99l5.52-.44a.56.56 0 00.48-.35z" />
          </svg>
        ),
      },
      {
        href: "/backoffice/settings/watchlists",
        label: "Watchlists",
        description: "Monitored mutual funds, issuers, and PMS strategies.",
        icon: (p) => (
          <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M5 5a2 2 0 012-2h10a2 2 0 012 2v16l-7-3.5L5 21z" />
          </svg>
        ),
      },
      {
        href: "/backoffice/settings/mcp",
        label: "Claude connection (MCP)",
        description: "Create a personal token to use Fund Horizon inside Claude.",
        icon: (p) => (
          <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
          </svg>
        ),
      },
      {
        href: "/backoffice/data-health",
        label: "Data health",
        description: "Upstream source registry, API freshness, and diagnostics.",
        icon: (p) => (
          <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M12 3l8 3v6c0 4.5-3.2 8-8 9-4.8-1-8-4.5-8-9V6zM9 12l2 2 4-4" />
          </svg>
        ),
      },
    ],
    icon: (p) => (
      <svg {...p} fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
      </svg>
    ),
  },
];

/** Pages a login may open. Empty/absent list = unrestricted. Admins are never restricted. */
export function canAccessPage(pages: string[] | undefined, role: string | undefined, path: string): boolean {
  if (role === "admin" || !pages?.length) return true;
  return pages.some((p) => path === p || (p !== "/backoffice" && path.startsWith(`${p}/`)));
}

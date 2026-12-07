"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import AddToWatchlist from "./AddToWatchlist";
import {
  addMfShortlist, getMfExplain, getMfManager, getMfPeers, getMfResearchDetail, getMutualFundPerformance,
  type FhExplain, type MfManagerInfo, type MfPerformance, type MfResearchDetail, type MfScreenerRow, type MutualFundItem,
} from "@/lib/backoffice";
import { useRecommended } from "@/lib/recommended";
import { AmcLogo } from "@/components/BrandLogo";
import FactsheetList from "@/components/backoffice/FactsheetList";
import FhScorePanel from "@/components/backoffice/FhScorePanel";
import { PanelBoundary } from "@/components/backoffice/FhHistoryPanel";
import FundQuartile from "@/components/backoffice/FundQuartile";
import MfManagerDrawer from "@/components/backoffice/MfManagerDrawer";
import MfResearchBlocks from "@/components/backoffice/MfResearchBlocks";
import { NavChart } from "@/components/FundCharts";
import FundTabs, { Icon, type FundTab } from "@/components/fund/FundTabs";
import { AssetAllocation, HoldingsTable, PeerTable, ReturnsCalculator, SectorAllocation } from "@/components/fund/FundExtras";
import type { FundPeers, FundPortfolio } from "@/lib/types";
import SignedValue from "@/components/terminal/SignedValue";
import { shortDisplayName } from "@/components/backoffice/mfDisplayName";
import { blankDash, classifyPlanOption, isNavStale } from "@/lib/backoffice-display";
import { formatISTDate, formatNumber } from "@/lib/terminal-format";
import { DEFAULT_PAGE_SIZE } from "@/lib/pagination";

import { useUrlPage, useUrlState, useUrlFlag } from "@/lib/useUrlState";
const TABS: FundTab[] = [
  { id: "fund-price", label: "Fund Price", icon: "line" }, { id: "performance", label: "Performance", icon: "trend" }, { id: "peers", label: "Peer Comparison", icon: "bars" },
  { id: "calculator", label: "Calculator", icon: "calculator" }, { id: "asset-allocation", label: "Asset Allocation", icon: "pie" }, { id: "sector-allocation", label: "Sector Allocation", icon: "donut" },
  { id: "holdings", label: "Holdings", icon: "wallet" }, { id: "fund-overview", label: "Overview", icon: "grid" }, { id: "about", label: "About", icon: "info" },
  { id: "compare", label: "Compare Funds", icon: "compare" }, { id: "faqs", label: "FAQs", icon: "help" },
];
// Top of the page (header card, metric boxes, tab bar): square-cornered glass boxes.
const BLUE = "text-[#004AC6] dark:text-[#8AB8FF]";
const EDGE = "border border-[#1B2B45]/20 dark:border-[#2B3644]";
const ACTION = "inline-flex items-center justify-center gap-1.5 rounded-[6px] border border-[#1B2B45]/25 bg-white/85 px-4 py-2 text-[14px] font-medium hover:border-[#004AC6] hover:bg-[#EFF6FF] dark:border-[#2B3644] dark:bg-[#171E27] dark:hover:bg-[#10243A]";
const CHIP = `rounded-[6px] bg-[#EFF6FF] px-3 py-1 text-[12px] font-medium dark:bg-[#202936] ${EDGE}`;
const METRIC = `flex min-w-0 flex-col gap-1 rounded-[6px] bg-[#EFF6FF]/60 px-4 py-4 lg:px-5 dark:bg-[#151D28] ${EDGE}`;
const MUTED = "text-[#706E6B] dark:text-[#A8B4C4]";
const H2 = "text-[20px] sm:text-[22px] font-semibold text-[#181818] dark:text-[#EDF2F7]";

/** A value tile, tinted green or red by sign like the design; plain when `plain`. */
function Tile({ label, value, unit = "%", plain = false, digits = 2 }: { label: string; value?: number | string | null; unit?: string; plain?: boolean; digits?: number }) {
  const n = typeof value === "number" ? value : undefined;
  const tint = plain || n === undefined ? "bg-[#F3F3F3] dark:bg-[#171E27]" : n < 0 ? "bg-[#FDE7E9] dark:bg-[#3A1519]" : "bg-[#E6F4EA] dark:bg-[#10291B]";
  return (
    <div className={`rounded-md p-3 ${tint}`}>
      <div className={`text-[12px] ${MUTED}`}>{label}</div>
      <div className="mt-1 text-[17px] font-semibold tabular-nums">
        {n === undefined ? "—" : plain ? `${n.toFixed(digits)}${unit}` : <SignedValue value={n} unit={unit} decimals={digits} />}
      </div>
    </div>
  );
}

const Section = ({ id, title, sub, children }: { id?: string; title?: string; sub?: string; children: React.ReactNode }) => (
  <section id={id} className="space-y-3 scroll-mt-28">
    {title && (
      <div>
        <h2 className={H2}>{title}</h2>
        {sub && <p className={`text-[13px] ${MUTED}`}>{sub}</p>}
      </div>
    )}
    {children}
  </section>
);

const PAGE_SIZES = [5, 10, 25, 50, 100];

function NavHistory({ perf, code }: { perf: MfPerformance; code: string }) {
  const [view, setView] = useUrlState<"monthly" | "quarterly" | "yearly">("navview", "monthly", { allowed: ["monthly", "quarterly", "yearly"] });
  const [year, setYear] = useUrlState<string>("navyear", "all");
  const [size, setSize] = useState(DEFAULT_PAGE_SIZE);
  const [page, setPage] = useUrlPage();
  const years = useMemo(() => Array.from(new Set(perf.history.map((h) => h.date.slice(0, 4)))), [perf.history]);
  const rows = useMemo(
    () =>
      perf.history.filter((h, i) => {
        const m = Number(h.date.slice(5, 7));
        return (i === 0 || view === "monthly" || (view === "quarterly" ? m % 3 === 0 : m === 3)) && (year === "all" || h.date.startsWith(year));
      }),
    [perf.history, view, year],
  );
  const pages = Math.max(1, Math.ceil(rows.length / size));
  const cur = Math.min(page, pages - 1);
  const exportCsv = () => {
    const csv = ["Date,NAV,1M %,1Y %,3Y %,5Y %", ...rows.map((h) => [h.date, h.nav, h.r1m, h.r1y, h.r3y, h.r5y].map((v) => v ?? "").join(","))].join("\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
    a.download = `nav-history-${code}.csv`;
    a.click();
    URL.revokeObjectURL(a.href);
  };
  return (
    <Section id="nav-history" title="NAV history" sub="Browse historical snapshots without a long scroll.">
      <div className="flex flex-wrap items-center gap-3">
        <div className="inline-flex overflow-hidden rounded-md border border-[#E5E5E5] dark:border-[#2B3644]">
          {(["monthly", "quarterly", "yearly"] as const).map((v) => (
            <button key={v} type="button" onClick={() => { setView(v); setPage(0); }} className={`px-3 py-1.5 text-[13px] capitalize ${view === v ? "bg-[#E8F1FB] text-[#0B5CAB] dark:bg-[#10243A] dark:text-[#1B96FF]" : ""}`}>{v}</button>
          ))}
        </div>
        <select aria-label="Year" value={year} onChange={(e) => { setYear(e.target.value); setPage(0); }} className="terminal-btn text-[13px] py-1.5 px-2">
          <option value="all">All years</option>
          {years.map((y) => <option key={y} value={y}>Year: {y}</option>)}
        </select>
        <button type="button" onClick={exportCsv} className="terminal-btn text-[13px] py-1.5 px-3">Export CSV</button>
      </div>
      <div className="overflow-x-auto">
        <table className="terminal-table w-full">
          <thead><tr><th>As on</th><th className="text-right">NAV (₹)</th><th className="text-right">1M</th><th className="text-right">1Y</th><th className="text-right">3Y</th><th className="text-right">5Y</th></tr></thead>
          <tbody>
            {rows.slice(cur * size, cur * size + size).map((h) => (
              <tr key={h.date}>
                <td>{formatISTDate(h.date)}</td>
                <td className="text-right font-semibold tabular-nums">{h.nav?.toFixed(4) ?? "—"}</td>
                {[h.r1m, h.r1y, h.r3y, h.r5y].map((v, i) => <td key={i} className="text-right"><SignedValue value={v} unit="%" /></td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-2 text-[13px]">
        <label className="flex items-center gap-2">Rows per page
          <select value={size} onChange={(e) => { setSize(Number(e.target.value)); setPage(0); }} className="terminal-btn py-1 px-2">{PAGE_SIZES.map((s) => <option key={s}>{s}</option>)}</select>
        </label>
        <div className="flex items-center gap-2">
          <button type="button" aria-label="Previous page" disabled={cur === 0} onClick={() => setPage(cur - 1)} className="terminal-btn px-2.5 py-1 disabled:opacity-40">‹</button>
          <span>{cur + 1} of {pages}</span>
          <button type="button" aria-label="Next page" disabled={cur >= pages - 1} onClick={() => setPage(cur + 1)} className="terminal-btn px-2.5 py-1 disabled:opacity-40">›</button>
        </div>
      </div>
    </Section>
  );
}

export default function FundDetailPage({ scheme }: { scheme: MutualFundItem & { fh_status?: string } }) {
  const code = scheme.scheme_code;
  const rec = useRecommended();
  const [peers, setPeers] = useState<FundPeers | null>(null);
  const [perf, setPerf] = useState<MfPerformance | null | undefined>(undefined);
  const [manager, setManager] = useState<MfManagerInfo | null>(null);
  const [managerOpen, setManagerOpen] = useUrlFlag("mgrinfo");
  const [detail, setDetail] = useState<MfResearchDetail | null>(null);
  const [fh, setFh] = useState<FhExplain | null>(null);
  const [copied, setCopied] = useState(false);
  const [form, setForm] = useState(false);
  const [reason, setReason] = useState("");
  const [msg, setMsg] = useState("");

  useEffect(() => {
    let off = false;
    getMutualFundPerformance(code).then((p) => !off && setPerf(p)).catch(() => !off && setPerf(null));
    getMfManager(code).then((m) => !off && setManager(m)).catch(() => undefined);
    getMfResearchDetail(code).then((d) => !off && setDetail(d)).catch(() => undefined);
    getMfPeers(code).then((p) => !off && setPeers(p)).catch(() => undefined);
    getMfExplain(code, "fh_score").then((e) => !off && setFh(e.fh ?? null)).catch(() => undefined);
    return () => { off = true; };
  }, [code]);
  useEffect(() => { document.title = `${scheme.scheme_name} | Fund Horizon`; }, [scheme.scheme_name]);

  const classified = classifyPlanOption(scheme.scheme_name, scheme.plan, scheme.option);
  const m = perf?.metrics ?? {};
  const mv = (k: string) => (typeof m[k] === "number" ? (m[k] as number) : undefined);
  const nav = scheme.latest_nav != null && scheme.latest_nav !== "" && Number.isFinite(Number(scheme.latest_nav)) ? `₹${formatNumber(Number(scheme.latest_nav), 4)}` : "—";
  const row = { code, name: scheme.scheme_name, plan: scheme.plan ?? "", cat: scheme.cat_key ?? "", is_fh_recommended: false, perf_label: "", risk_label: "", ops_label: "", fh_status: scheme.fh_status } as MfScreenerRow;

  const pf = detail?.portfolio;
  const portfolio: FundPortfolio | null = pf?.available
    ? {
        holdings: pf.holdings.map((h) => ({ name: h.name ?? null, isin: h.isin ?? null, sector: h.sector ?? null, weight_pct: h.weight_pct ?? null, instrument_type: h.instrument_type ?? null })),
        sectors: pf.sectors.filter((x) => x.sector && x.weight_pct != null).map((x) => ({ sector: x.sector as string, weight_pct: x.weight_pct as number })),
        unclassified_pct: pf.unclassified_pct ?? 0, total_weight_pct: pf.total_weight_pct ?? 0,
        summary: { holdings_count: pf.summary?.holdings_count ?? pf.holdings.length, top10_concentration_pct: pf.summary?.top10_concentration_pct ?? null, top_holding_pct: pf.summary?.top_holding_pct ?? null, cash_pct: pf.summary?.cash_pct ?? null },
        as_of: pf.as_of ?? null, source: pf.source ?? null, amc: pf.amc ?? null, coverage_pct: pf.coverage_pct ?? null, note: pf.note ?? null,
      }
    : null;
  const f = (v?: number) => (v === undefined ? "not available" : `${v.toFixed(1)}%`);
  const faqs: [string, string][] = [
    [
      `What returns has ${shortDisplayName(scheme.scheme_name)} delivered?`,
      `Over the last 1 year: ${f(mv("ret_1y"))}. Annual average (CAGR): 3 years at ${f(mv("cagr_3y"))}, and 5 years at ${f(mv("cagr_5y"))}${perf ? ` (as of ${formatISTDate(perf.as_of)})` : ""}. Returns compound over time, but past results do not guarantee future performance.`,
    ],
    [
      "How risky is this fund, and what does it mean for me?",
      `3-year volatility is ${f(mv("vol_3y"))} (lower means smoother day-to-day value). In its worst historical market crash, it dropped ${f(mv("max_drawdown_all"))} from peak to bottom before recovering. Suitable for investors who can stay invested through market ups and downs.`,
    ],
    [
      "What is the expense ratio (annual fee)?",
      scheme.ter_pct
        ? `${Number(scheme.ter_pct).toFixed(2)}% per year for the ${classified.plan || "Regular"} plan. This fee is automatically deducted from the fund's daily NAV—you never pay an out-of-pocket invoice.`
        : "Fee details are not currently on file for this plan.",
    ],
    [
      "What does this fund invest in?",
      portfolio
        ? `A diversified basket of ${portfolio.summary.holdings_count} companies/holdings as of ${portfolio.as_of ?? "the latest disclosure"}. Check the Holdings & Sector Allocation breakdown above to see exactly where your money goes.`
        : "Monthly portfolio disclosure is currently updating; holdings are shown only from verified AMC files.",
    ],
    [
      "How long should I stay invested in this fund?",
      scheme.category?.toLowerCase().includes("liquid") || scheme.category?.toLowerCase().includes("overnight")
        ? "Suitable for short-term parking (days to a few months)."
        : scheme.category?.toLowerCase().includes("debt")
        ? "Recommended holding horizon is 1 to 3 years."
        : "Equity and hybrid funds work best over a 3 to 5+ year horizon so compounding can smooth out short-term market dips.",
    ],
  ];

  const copy = async () => {
    const text = [`Scheme: ${scheme.scheme_name}`, `Code: ${code}`, `AMC: ${scheme.amc_name || "—"}`, `Category: ${scheme.category || "—"}`, `Plan: ${classified.plan || "—"}`, `Option: ${classified.option || "—"}`, `Latest NAV: ${nav}`, `NAV date: ${formatISTDate(scheme.nav_date)}`, `TER: ${scheme.ter_pct ? `${Number(scheme.ter_pct).toFixed(2)}%` : "—"}`, `ISIN Growth: ${blankDash(scheme.isin_growth)}`].join("\n");
    try { await navigator.clipboard.writeText(text); setCopied(true); setTimeout(() => setCopied(false), 2000); } catch { /* clipboard blocked */ }
  };
  const shortlist = async () => {
    try { await addMfShortlist(code, reason.trim() || undefined); setMsg("Added to the shortlist."); setForm(false); } catch (e) { setMsg(e instanceof Error ? e.message : "Could not add to the shortlist."); }
  };

  const returns = (
    <Section id="returns" title="Returns across horizons" sub={perf ? `As of ${formatISTDate(perf.as_of)} · ${m.history_years ?? "—"} years of available history` : undefined}>
      <div className="grid gap-4 lg:grid-cols-[4fr_5fr]">
        <div>
          <div className={`mb-2 text-[13px] font-semibold`}>Point-to-point returns</div>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            {([["1 Month", "ret_1m"], ["3 Month", "ret_3m"], ["6 Month", "ret_6m"], ["1 Year", "ret_1y"]] as const).map(([l, k]) => <Tile key={k} label={l} value={mv(k)} />)}
          </div>
        </div>
        <div>
          <div className="mb-2 text-[13px] font-semibold">Annualised returns · CAGR</div>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
            {([["3 Year", "cagr_3y"], ["5 Year", "cagr_5y"], ["7 Year", "cagr_7y"], ["10 Year", "cagr_10y"], ["Since inception", "cagr_since_inception"]] as const).map(([l, k]) => <Tile key={k} label={l} value={mv(k)} />)}
          </div>
        </div>
      </div>
    </Section>
  );
  const risk = (
    <Section id="risk" title="Risk at a glance" sub="Drawdown = largest fall from a previous peak.">
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
        <Tile label="Volatility (3Y)" value={mv("vol_3y")} plain />
        <Tile label="Max drawdown (3Y)" value={mv("max_drawdown_3y")} />
        <Tile label="Max drawdown (all history)" value={mv("max_drawdown_all")} />
        <Tile label="Sharpe (3Y)" value={mv("sharpe_3y")} unit="" plain />
        <Tile label="Sortino (3Y)" value={mv("sortino_3y")} unit="" plain />
      </div>
    </Section>
  );
  const rankings = (
    <Section id="rankings">
      <FundQuartile name={scheme.scheme_name} cat={scheme.cat_key ?? scheme.category} plan={classified.plan} />
    </Section>
  );
  const score = (
    <Section id="fh-score" title="FH score" sub="Our own score out of 100, built by comparing the fund with similar funds.">
      {fh ? <PanelBoundary><FhScorePanel fh={fh} row={row} /></PanelBoundary> : <p className={`text-[13px] ${MUTED}`}>Computing the FH score…</p>}
    </Section>
  );
  const managerBlock = (
    <Section title="Fund manager">
      {manager ? (
        <div className="text-[14px]">
          <button type="button" onClick={() => setManagerOpen(true)} className="text-[18px] font-semibold text-[#0176D3] dark:text-[#1B96FF] hover:underline">{manager.manager_name}</button>
          <div className={MUTED}>Since {manager.manager_start ? formatISTDate(manager.manager_start) : "—"}{manager.tenure_years != null ? ` · ${manager.tenure_years.toFixed(1)} years` : ""}</div>
          <button type="button" onClick={() => setManagerOpen(true)} className="mt-1 text-[#0176D3] dark:text-[#1B96FF] hover:underline">View all funds by this manager →</button>
        </div>
      ) : <p className={`text-[13px] ${MUTED}`}>No manager on file for this scheme.</p>}
    </Section>
  );
  const identity = (
    <Section title="Identification & settlement">
      <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-1.5 text-[14px]">
        {([
          ["AMFI scheme code", code],
          ["ISIN (Growth)", blankDash(scheme.isin_growth)],
          ["ISIN (Dividend)", blankDash(scheme.isin_div)],
          ["Fund house", scheme.amc_name || "—"],
          ["Category", scheme.category || "—"],
          ["Category benchmark", scheme.benchmark || row?.benchmark || "SEBI TRI Benchmark"],
        ] as const).map(([k, v]) => (
          <React.Fragment key={k}><dt className={MUTED}>{k}</dt><dd className="font-medium">{v}</dd></React.Fragment>
        ))}
      </dl>
    </Section>
  );

  return (
    <div className="w-full space-y-6 px-4 py-4 sm:px-6">
      <div className="space-y-2">
        <div className="flex items-center justify-between gap-4">
          <Link href="/backoffice/mutual-funds" className={`inline-flex items-center gap-1.5 text-[12px] font-medium uppercase tracking-wide hover:underline ${BLUE}`}><Icon name="back" />Mutual funds</Link>
          <nav aria-label="Breadcrumb" className={`hidden items-center gap-2 text-[13px] sm:flex ${MUTED}`}><Link href="/backoffice/mutual-funds" className="hover:underline">Mutual funds</Link><span aria-hidden>/</span><span className="text-[#181818] dark:text-[#EDF2F7]">{shortDisplayName(scheme.scheme_name)}</span></nav>
        </div>
        <p className="text-[28px] font-semibold leading-tight sm:text-[32px]">Fund detail</p>
      </div>

      <section aria-label="Fund overview" className={`space-y-6 rounded-[6px] bg-white/75 p-4 shadow-[0_8px_32px_rgba(37,99,235,0.05)] dark:bg-[#171E27] sm:p-6 ${EDGE}`}>
        <div className="flex flex-col gap-6 xl:flex-row xl:items-start xl:justify-between">
          <div className="flex min-w-0 items-start gap-4">
            {scheme.amc_name && <AmcLogo amc={scheme.amc_name} className="h-14 min-w-14 shrink-0 text-[10px]" />}
            <div className="min-w-0 space-y-2">
              <div>
                <h1 className="text-balance text-[30px] font-semibold leading-tight lg:text-[40px]">{shortDisplayName(scheme.scheme_name)}</h1>
                <div className={`text-[14px] ${MUTED}`}>{scheme.amc_name || "Asset management company"}</div>
              </div>
              <div className="flex flex-wrap items-center gap-2 pt-1">
                {[classified.plan, classified.option, code].filter(Boolean).map((t) => <span key={String(t)} className={`${CHIP} tabular-nums ${MUTED}`}>{t}</span>)}
                <button type="button" aria-pressed={rec.isMfRecommended(code)} onClick={() => rec.toggleMf(code, scheme.scheme_name)} title="Toggle FH Recommended" className={`inline-flex items-center gap-1.5 rounded-[6px] border border-[#004AC6]/40 px-3 py-1 text-[12px] font-medium ${rec.isMfRecommended(code) ? "bg-[#004AC6] text-white" : `bg-[#EFF6FF] dark:bg-[#10243A] ${BLUE}`}`}><Icon name="star" className="h-3.5 w-3.5" />{rec.isMfRecommended(code) ? "FH Recommended" : "Mark recommended"}</button>
                {isNavStale(scheme.nav_date) && <span className="rounded-[6px] bg-[#FFF4D6] px-3 py-1 text-[12px] text-[#7A5600] dark:bg-[#3A2E0A] dark:text-[#FBBF24]">Stale NAV</span>}
              </div>
            </div>
          </div>

          <div className="flex shrink-0 flex-wrap items-center gap-2.5">
            {!form ? (
              <button type="button" onClick={() => { setReason(""); setForm(true); }} className={ACTION}><Icon name="star" className={`h-4 w-4 ${BLUE}`} />Add to shortlist</button>
            ) : (
              <span className="flex flex-wrap items-center gap-1.5">
                <input aria-label="Shortlist reason" value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Reason (optional)" maxLength={200} className="terminal-input text-[13px] py-1 px-2" />
                <button type="button" onClick={shortlist} className="terminal-btn-accent text-[13px] py-1 px-3">Save</button>
                <button type="button" onClick={() => setForm(false)} className="terminal-btn text-[13px] py-1 px-2">Cancel</button>
              </span>
            )}
            <AddToWatchlist code={code} className={ACTION} label={<><Icon name="bookmark" className={`h-4 w-4 ${BLUE}`} />Watchlist</>} />
            <button type="button" onClick={copy} className={ACTION}><Icon name="copy" />{copied ? "Copied" : "Copy details"}</button>
            {perf?.publicPage && <a href={`/funds/${code}`} target="_blank" rel="noreferrer" className={ACTION}>Public page<Icon name="external" /></a>}
          </div>
        </div>
        {msg && <p className={`text-[12px] ${MUTED}`}>{msg}</p>}

        <div className="grid gap-4 border-t border-[#1B2B45]/15 pt-5 dark:border-[#2B3644] md:grid-cols-3">
          <div className={METRIC}><div className={`text-[12px] font-medium ${MUTED}`}>Latest NAV</div><div className="text-[26px] font-semibold leading-tight tabular-nums lg:text-[32px]">{nav}</div><div className={`text-[13px] ${MUTED}`}>As of {formatISTDate(scheme.nav_date)}</div></div>
          <div className={METRIC}><div className={`text-[12px] font-medium ${MUTED}`}>Expense ratio (TER)</div><div className="text-[26px] font-semibold leading-tight tabular-nums lg:text-[32px]">{scheme.ter_pct ? `${Number(scheme.ter_pct).toFixed(2)}%` : "—"}</div>{classified.plan && <div className={`text-[13px] ${MUTED}`}>{classified.plan} plan</div>}</div>
          <div className={METRIC}><div className={`text-[12px] font-medium ${MUTED}`}>Fund manager</div>
            {manager ? <><button type="button" onClick={() => setManagerOpen(true)} className={`text-left text-[24px] font-semibold leading-tight hover:underline ${BLUE}`}>{manager.manager_name}</button><div className={`text-[13px] ${MUTED}`}>Since {manager.manager_start ? formatISTDate(manager.manager_start) : "—"}</div></> : <div className="text-[24px] font-semibold">—</div>}
          </div>
        </div>
      </section>

      <FundTabs
        tabs={TABS}
        boxed
        barCls="bg-white dark:bg-[#10151C]"
        activeCls="bg-[#004AC6] text-white"
        idleCls="text-[#5B6B85] hover:bg-[#EFF6FF] hover:text-[#004AC6] dark:text-[#A8B4C4] dark:hover:bg-[#10243A]"
      />

      {perf === undefined && <p className={`text-[13px] ${MUTED}`}>Loading performance…</p>}
      {perf === null && <div className="terminal-panel p-3 text-[13px]"><span className={MUTED}>No performance data: the dataset covers Growth-option, open-ended schemes only.</span></div>}

      <div id="fund-price" className="scroll-mt-28 space-y-6">
        {perf && <Section title="NAV chart"><NavChart navs={[...perf.history].reverse().flatMap((h) => (h.nav == null ? [] : [{ date: h.date, nav: h.nav }]))} /></Section>}
        {perf ? <NavHistory perf={perf} code={code} /> : <p className={`text-[13px] ${MUTED}`}>No NAV history for this scheme.</p>}
      </div>

      <div id="performance" className="scroll-mt-28 space-y-6">
        {perf && <>{returns}{risk}</>}
        {perf && (
          <Section title="Consistency of returns">
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
              <Tile label="Rolling 1Y win %" value={detail?.roll_win_pct ?? undefined} plain digits={1} />
              <Tile label="Calendar win %" value={detail?.cal_win_pct ?? undefined} plain digits={1} />
              <Tile label="SIP CAGR 3Y" value={detail?.sip_cagr_3y ?? undefined} />
              <Tile label="SIP CAGR 5Y" value={detail?.sip_cagr_5y ?? undefined} />
            </div>
            <p className={`text-[12px] ${MUTED}`}>Win percentages are against the category median.</p>
          </Section>
        )}
        {perf && (
          <Section title="Risk against peers">
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
              <Tile label="Downside deviation (3Y)" value={detail?.downside_dev_3y ?? undefined} plain />
              <Tile label="Calmar (3Y)" value={detail?.calmar_3y ?? undefined} unit="" plain />
              <Tile label="Sharpe percentile (3Y)" value={detail?.pct_sharpe_3y ?? undefined} unit="" plain digits={0} />
              <Tile label="Sortino percentile (3Y)" value={detail?.pct_sortino_3y ?? undefined} unit="" plain digits={0} />
              <Tile label="Alpha percentile (3Y)" value={detail?.pct_alpha_3y ?? undefined} unit="" plain digits={0} />
              <Tile label="Volatility percentile (3Y)" value={detail?.pct_vol_3y ?? undefined} unit="" plain digits={0} />
              <Tile label="Drawdown percentile (3Y)" value={detail?.pct_max_dd_3y ?? undefined} unit="" plain digits={0} />
            </div>
            <p className={`text-[12px] ${MUTED}`}>Percentiles rank the fund among its category and plan peers; higher is better.</p>
          </Section>
        )}
        {score}
        {rankings}
      </div>

      <Section id="peers" title="Peer comparison">
        {peers?.peers?.length ? <PeerTable data={peers} code={code} hrefBase="/backoffice/mutual-funds" /> : <p className={`text-[13px] ${MUTED}`}>No peers on file for this category and plan.</p>}
      </Section>

      <Section id="calculator" title="Returns calculator">
        <ReturnsCalculator cagr={{ "3Y": mv("cagr_3y") != null ? (mv("cagr_3y") as number) / 100 : null, "5Y": mv("cagr_5y") != null ? (mv("cagr_5y") as number) / 100 : null }} />
      </Section>

      <Section id="asset-allocation" title="Asset allocation"><AssetAllocation p={portfolio} /></Section>
      <Section id="sector-allocation" title="Sector allocation"><SectorAllocation p={portfolio} /></Section>
      <Section id="holdings" title="Holdings"><HoldingsTable p={portfolio} /></Section>

      <div id="fund-overview" className="scroll-mt-28 space-y-6">
        {managerBlock}
        {identity}
        <Section title="Research coverage" sub="Missing data is shown explicitly, never estimated."><MfResearchBlocks researchDetail={detail} /></Section>
        <Section title="Factsheets"><FactsheetList kind="mf" id={code} /></Section>
        <Section title="Research & external links">
          <div className="flex flex-wrap gap-3 text-[13px]">
            <a className="terminal-btn px-3 py-1.5" target="_blank" rel="noreferrer" href={`https://api.mfapi.in/mf/${code}`}>Historical NAV feed ↗</a>
            <a className="terminal-btn px-3 py-1.5" target="_blank" rel="noreferrer" href={`https://www.google.com/search?q=${encodeURIComponent([scheme.scheme_name, "NAV google finance"].join(" "))}`}>Google Finance search ↗</a>
          </div>
        </Section>
      </div>

      <Section id="about" title={`About ${shortDisplayName(scheme.scheme_name)}`}>
        <div className="space-y-4">
          <p className="text-[14px] leading-relaxed text-[#181C22] dark:text-[#EDF2F7]">
            <strong>{shortDisplayName(scheme.scheme_name)}</strong> is an open-ended <strong>{scheme.category || "equity"}</strong> mutual fund scheme managed by <strong>{scheme.amc_name || "its fund house"}</strong> ({[classified.plan, classified.option].filter(Boolean).join(" · ") || "Regular Plan · Growth"}). It pools investor capital to build a disciplined, diversified portfolio aligned with SEBI mutual fund guidelines.
          </p>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 pt-1">
            <div className="rounded-xl border border-[#E5E5E5] bg-[#F8FAFC] p-3.5 dark:border-[#2B3644] dark:bg-[#151D28]">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-[#706E6B] dark:text-[#A8B4C4]">Fund House</span>
              <p className="mt-1 text-sm font-bold text-[#181C22] dark:text-white truncate">{scheme.amc_name || "—"}</p>
              <span className="text-[11px] text-[#706E6B] dark:text-[#A8B4C4]">Registered AMC</span>
            </div>

            <div className="rounded-xl border border-[#E5E5E5] bg-[#F8FAFC] p-3.5 dark:border-[#2B3644] dark:bg-[#151D28]">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-[#706E6B] dark:text-[#A8B4C4]">Category &amp; Style</span>
              <p className="mt-1 text-sm font-bold text-[#181C22] dark:text-white truncate">{scheme.category || "Equity"}</p>
              <span className="text-[11px] text-[#706E6B] dark:text-[#A8B4C4]">{classified.plan || "Regular Plan"}</span>
            </div>

            <div className="rounded-xl border border-[#E5E5E5] bg-[#F8FAFC] p-3.5 dark:border-[#2B3644] dark:bg-[#151D28]">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-[#706E6B] dark:text-[#A8B4C4]">Track Record</span>
              <p className="mt-1 text-sm font-bold text-[#181C22] dark:text-white">{m.history_years ? `${m.history_years} Years` : "—"}</p>
              <span className="text-[11px] text-[#706E6B] dark:text-[#A8B4C4]">NAV history on record</span>
            </div>

            <div className="rounded-xl border border-[#E5E5E5] bg-[#F8FAFC] p-3.5 dark:border-[#2B3644] dark:bg-[#151D28]">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-[#706E6B] dark:text-[#A8B4C4]">Latest NAV</span>
              <p className="mt-1 text-sm font-bold text-[#0176D3] dark:text-[#1B96FF]">{nav}</p>
              <span className="text-[11px] text-[#706E6B] dark:text-[#A8B4C4]">As of {formatISTDate(scheme.nav_date)}</span>
            </div>
          </div>

          <div className="rounded-xl border border-[#C5DDF7] bg-[#F0F7FD] p-3.5 dark:border-[#1E4976] dark:bg-[#0B2138] text-xs text-[#204066] dark:text-[#CBE4FC] flex items-start gap-2.5">
            <span className="text-base leading-none">💡</span>
            <div>
              <span className="font-semibold text-[#0B3A6E] dark:text-white">Investor takeaway: </span>
              {scheme.category?.toLowerCase().includes("flexi")
                ? "Flexi-cap strategies have the statutory mandate to dynamically invest across large-cap, mid-cap, and small-cap stocks without market-cap caps, giving fund managers flexibility across economic cycles."
                : scheme.category?.toLowerCase().includes("large")
                ? "Large-cap strategies focus predominantly on the top 100 established market leaders, providing stability and steady compounding."
                : "Diversified portfolio allocation spreads single-stock company risk across multiple sectors and industry leaders."}
            </div>
          </div>
        </div>
      </Section>

      <Section id="compare" title="Compare funds">
        <p className={`text-[13px] ${MUTED}`}>Select this fund and others in the screener, then open the comparison tray.</p>
        <Link href="/backoffice/mutual-funds" className="terminal-btn inline-block px-3 py-1.5 text-[13px]">Open the screener →</Link>
      </Section>

      <Section id="faqs" title="Frequently asked questions">
        {faqs.map(([q, a]) => (
          <details key={q} className="group border-b border-[#E5E5E5] py-2 dark:border-[#2B3644]">
            <summary className="flex cursor-pointer list-none items-center justify-between text-[14px] font-medium">{q}<span className="ml-2 transition-transform group-open:rotate-45">+</span></summary>
            <p className={`mt-1.5 text-[13px] ${MUTED}`}>{a}</p>
          </details>
        ))}
      </Section>

      <p className={`border-t border-[#E5E5E5] dark:border-[#2B3644] pt-3 text-[12px] ${MUTED}`}>Past performance is not a guide to future returns. Descriptive data, not investment advice. Source: AMFI, mfapi.in, Advisorkhoj.</p>
      {managerOpen && manager && <MfManagerDrawer manager={manager} onClose={() => setManagerOpen(false)} />}
    </div>
  );
}

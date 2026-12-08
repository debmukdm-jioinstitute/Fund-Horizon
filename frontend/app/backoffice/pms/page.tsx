"use client";

import React, { Suspense, useCallback, useDeferredValue, useEffect, useMemo, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useUrlFlag, useUrlId, useUrlPage, useUrlState } from "@/lib/useUrlState";
import { useFullScreen } from "@/components/backoffice/SectionLauncher";
import PmsHome from "@/components/backoffice/PmsHome";
import { PmsLogo } from "@/components/BrandLogo";
import Link from "next/link";
import { useRecommended } from "@/lib/recommended";
import CompareTray from "@/components/compare/CompareTray";
import CompareView from "@/components/compare/CompareView";
import { pmsCompareId, useCompareSelection } from "@/lib/compare-selection";
import {
  getPmsStrategies,
  PmsStrategyItem,
  evaluatePmsScreening,
  pmsInceptionYears,
  PMS_BENCHMARKS,
} from "@/lib/backoffice";
import { formatCrore, formatISTDate } from "@/lib/terminal-format";
import SignedValue from "@/components/terminal/SignedValue";
import PmsStrategyDrawer from "@/components/backoffice/PmsStrategyDrawer";
import PmsManagerDrawer from "@/components/backoffice/PmsManagerDrawer";
import PmsDocumentModal from "@/components/backoffice/PmsDocumentModal";
import PmsMatrixModal from "@/components/backoffice/PmsMatrixModal";
import PmsMethodologyModal from "@/components/backoffice/PmsMethodologyModal";
import InfoTip, { InfoTipMeta } from "@/components/InfoTip";
import {
  approachesMatch,
  isMissingNumber,
  normalizeApproach,
  normalizeProviderName,
  pmsReturnWarning,
  pmsCellReturnWarning,
  getPmsMissingReturnReason,
} from "@/lib/backoffice-display";
import DropdownClose from "@/components/DropdownClose";
import { DEFAULT_PAGE_SIZE } from "@/lib/pagination";

type SortKey = "aum" | "return_1m" | "return_1y" | "return_3y" | "return_si" | "track" | "name" | "score";
const PAGE_SIZE = DEFAULT_PAGE_SIZE;

function ReturnCell({
  value,
  warning,
  horizon,
  strategy,
}: {
  value?: number | null;
  warning?: string | null;
  horizon?: "1m" | "3m" | "6m" | "1y" | "3y" | "5y" | "si";
  strategy?: PmsStrategyItem;
}) {
  if (isMissingNumber(value)) {
    const reason = horizon && strategy ? getPmsMissingReturnReason(horizon, strategy) : null;
    const badge = reason && reason.short !== "—" ? reason.short : null;
    return (
      <span
        className="text-[#706E6B] dark:text-[#A8B4C4] font-normal cursor-help inline-flex items-center justify-end"
        title={reason?.tooltip ?? "No data reported to APMI"}
      >
        {badge ? (
          <span className="text-[10px] px-1 py-0.2 rounded bg-[#F0F3F6] dark:bg-[#202936] text-[#706E6B] dark:text-[#A8B4C4] border border-[#E5E5E5] dark:border-[#2B3644]">
            {badge}
          </span>
        ) : (
          <span className="text-[10px] px-1 rounded bg-[#F0F3F6] dark:bg-[#202936] border border-[#E5E5E5] dark:border-[#2B3644]">Not reported</span>
        )}
      </span>
    );
  }
  return (
    <span className="inline-flex items-center justify-end gap-1">
      <SignedValue value={value} unit="%" />
      {warning && (
        <span
          className="text-[11px] text-[#B45309] dark:text-[#FBBF24]"
          title={warning}
          aria-label={warning}
        >
          ⚠
        </span>
      )}
    </span>
  );
}

function SortHeader({
  label,
  column,
  sortKey,
  sortDir,
  align = "left",
  onSort,
  metric,
  meta,
}: {
  label: string;
  column: SortKey;
  sortKey: SortKey;
  sortDir: "asc" | "desc";
  align?: "left" | "right";
  onSort: (key: SortKey) => void;
  metric?: string;
  meta?: InfoTipMeta | null;
}) {
  const active = sortKey === column;
  return (
    <th className={align === "right" ? "text-right" : undefined} aria-sort={active ? (sortDir === "asc" ? "ascending" : "descending") : "none"}>
      <div className={`inline-flex items-center ${align === "right" ? "justify-end" : ""}`}>
        <button
          type="button"
          onClick={() => onSort(column)}
          className={`inline-flex items-center gap-1 uppercase tracking-wider text-[#706E6B] dark:text-[#A8B4C4] hover:text-[#181818] dark:hover:text-[#EDF2F7]`}
        >
          <span>{label}</span>
          <span className="font-mono text-[10px]" aria-hidden>
            {active ? (sortDir === "asc" ? "▲" : "▼") : "↕"}
          </span>
        </button>
        {metric && <InfoTip metric={metric} meta={meta} />}
      </div>
    </th>
  );
}

export default function PmsTrackerPage() {
  return (
    <Suspense fallback={null}>
      <PmsTracker />
    </Suspense>
  );
}

function PmsTracker() {
  const params = useSearchParams();
  const router = useRouter();
  const urlQuery = params.get("q") ?? "";
  // No section in the URL = PMS home: filters plus one card per view; each card opens its view in a new tab, full screen.
  const section = params.get("section");
  const home = !section && !urlQuery;  // a search link (?q=) goes straight to results
  useFullScreen(params.get("full") === "1");
  const compare = useCompareSelection("pms");
  const rec = useRecommended();
  const [pmsRecDropdownOpen, setPmsRecDropdownOpen] = useState(false);
  const [newPmsId, setNewPmsId] = useState("");
  const [newPmsName, setNewPmsName] = useState("");
  const [strategies, setStrategies] = useState<PmsStrategyItem[]>([]);
  const [asOf, setAsOf] = useState<string | undefined>();
  const [strategyKey, setStrategyKey] = useUrlId("strategy", { push: true });
  const selectedStrategy = strategyKey ? strategies.find((s) => (s.ia_id ?? s.id) === strategyKey) ?? null : null;
  const setSelectedStrategy = (s: PmsStrategyItem | null) => setStrategyKey(s ? (s.ia_id ?? s.id ?? null) : null);
  const [selectedManager, setSelectedManager] = useUrlId("manager", { push: true });
  const [managerProvider, setManagerProvider] = useUrlId("provider", { push: true });
  const [strategiesLoading, setStrategiesLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [meta, setMeta] = useState<Record<string, InfoTipMeta> | undefined>();

  const [categoryFilter, setCategoryFilter] = useState(params.get("approach") ?? (section?.startsWith("fh-") ? "fh-recommended" : "all"));
  const [fhSubTab, setFhSubTab] = useUrlState<"returns" | "details">("fhtab", section === "fh-details" ? "details" : "returns", { allowed: ["returns", "details"] });
  const [search, setSearch] = useState(urlQuery);
  const [sortKey, setSortKey] = useUrlState<SortKey>("sort", "aum");
  const [sortDir, setSortDir] = useUrlState<"asc" | "desc">("dir", "desc", { allowed: ["asc", "desc"] });
  const [page, setPage] = useUrlPage();
  const [docModalOpen, setDocModalOpen] = useUrlFlag("doc");
  const [matrixModalOpen, setMatrixModalOpen] = useUrlFlag("matrix");
  const [selectedBenchmark, setSelectedBenchmark] = useState(params.get("bench") ?? "BSE 500 TRI");
  const [methodologyModalOpen, setMethodologyModalOpen] = useUrlFlag("method");
  const [methodologyStrategy, setMethodologyStrategy] = useState<PmsStrategyItem | null>(null);

  useEffect(() => {
    async function load() {
      try {
        setStrategiesLoading(true);
        const res = await getPmsStrategies();
        setStrategies(res.data || []);
        setAsOf(res.as_of);
        setMeta(res.meta);
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : "Failed to load PMS data");
      } finally {
        setStrategiesLoading(false);
      }
    }
    load();
  }, []);

  const isRecommended = categoryFilter === "fh-recommended";
  // useRecommended() returns a new object every render, so key on the IDs themselves or the filter+sort below reruns on every render
  const recKey = Object.keys(rec.pmsMap).sort().join("|");
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const isStrategyRecommended = useCallback((s: PmsStrategyItem) => Boolean(s.ia_id && rec.isPmsRecommended(s.ia_id)) || Boolean(s.is_fh_recommended), [recKey]);
  const deferredSearch = useDeferredValue(search); // keep typing responsive while the list re-filters
  const fhRecCount = strategies.filter(isStrategyRecommended).length;

  const approachOptions = useMemo(() => {
    const set = new Set<string>();
    for (const s of strategies) {
      const label = normalizeApproach(s.investment_approach || s.strategy_type);
      if (label) set.add(label);
    }
    return Array.from(set).sort((a, b) => a.localeCompare(b));
  }, [strategies]);

  const filtersActive = Boolean(search.trim()) || categoryFilter !== "all" || sortKey !== "aum" || sortDir !== "desc";

  const evaluatedStrategies = useMemo(() => {
    return strategies.map((s) => {
      const evalRes = evaluatePmsScreening(s, selectedBenchmark);
      return {
        ...s,
        benchmark_name: selectedBenchmark,
        fh_score: evalRes.score,
        fh_rating: evalRes.rating,
        fh_signal: evalRes.signal,
        fh_signal_reasons: evalRes.reasons,
      };
    });
  }, [strategies, selectedBenchmark]);

  const filteredStrategies = useMemo(() => {
    const q = deferredSearch.trim().toLowerCase();
    const rows = evaluatedStrategies.filter((s) => {
      if (isRecommended) {
        if (!isStrategyRecommended(s)) return false;
      } else if (categoryFilter !== "all") {
        if (!approachesMatch(s.investment_approach || s.strategy_type, categoryFilter)) return false;
      }
      if (!q) return true;
      const provider = normalizeProviderName(s.provider_name).toLowerCase();
      return (
        (s.strategy_name || "").toLowerCase().includes(q) ||
        (s.provider_name || "").toLowerCase().includes(q) ||
        provider.includes(q) ||
        (s.principal_officer || "").toLowerCase().includes(q)
      );
    });

    const dir = sortDir === "asc" ? 1 : -1;
    const numVal = (s: PmsStrategyItem) => {
      if (sortKey === "aum") return s.aum_crore;
      if (sortKey === "return_1m") return s.return_1m_pct;
      if (sortKey === "return_1y") return s.return_1y_pct;
      if (sortKey === "return_3y") return s.return_3y_cagr_pct;
      if (sortKey === "return_si") return s.return_since_inception_pct;
      if (sortKey === "track") return pmsInceptionYears(s.inception_date) ?? undefined;
      if (sortKey === "score") return s.fh_score;
      return undefined;
    };
    rows.sort((a, b) => {
      if (sortKey === "name") {
        return dir * (a.strategy_name || "").localeCompare(b.strategy_name || "");
      }
      const av = numVal(a);
      const bv = numVal(b);
      const aMissing = isMissingNumber(av);
      const bMissing = isMissingNumber(bv);
      if (aMissing && bMissing) return (a.strategy_name || "").localeCompare(b.strategy_name || "");
      if (aMissing) return 1;
      if (bMissing) return -1;
      return dir * ((av as number) - (bv as number));
    });
    return rows;
  }, [evaluatedStrategies, isRecommended, categoryFilter, deferredSearch, sortKey, sortDir, isStrategyRecommended]);

  const pageInit = React.useRef(true); // first run must keep ?pg= from the link
  useEffect(() => {
    if (pageInit.current) { pageInit.current = false; return; }
    setPage(0);
  }, [categoryFilter, search, sortKey, sortDir, isRecommended, selectedBenchmark, setPage]);

  const pageCount = Math.max(1, Math.ceil(filteredStrategies.length / PAGE_SIZE));
  const safePage = Math.min(page, pageCount - 1);
  const pageRows = filteredStrategies.slice(safePage * PAGE_SIZE, safePage * PAGE_SIZE + PAGE_SIZE);
  const from = filteredStrategies.length === 0 ? 0 : safePage * PAGE_SIZE + 1;
  const to = Math.min(filteredStrategies.length, (safePage + 1) * PAGE_SIZE);

  function handleSort(key: SortKey) {
    if (sortKey === key) setSortDir(sortDir === "asc" ? "desc" : "asc");
    else {
      setSortKey(key);
      setSortDir(key === "name" ? "asc" : "desc");
    }
  }

  function clearFilters() {
    setSearch("");
    setCategoryFilter("all");
    setSortKey("aum");
    setSortDir("desc");
    setPage(0);
  }

  const sectionHref = (s: string) => {
    const p = new URLSearchParams({ section: s, full: "1" });
    if (search) p.set("q", search);
    if (categoryFilter !== "all" && !s.startsWith("fh-")) p.set("approach", categoryFilter);
    if (selectedBenchmark !== "BSE 500 TRI") p.set("bench", selectedBenchmark);
    return `/backoffice/pms?${p.toString()}`;
  };
  const LAUNCH = [
    { key: "all", title: "All strategies", tag: "Returns · AUM · FH signal", text: "Every PMS strategy with returns, AUM, FH rating and signal, sortable and searchable." },
    { key: "fh-returns", title: "FH Recommended: returns", tag: "Recommended · Performance", text: "Our recommended strategies against the chosen benchmark, period by period." },
    { key: "fh-details", title: "FH Recommended: details", tag: "Recommended · Structure and fees", text: "Structure, fees, manager and inception for each recommended strategy." },
  ].map((i) => ({ ...i, href: sectionHref(i.key) }));

  const bench = PMS_BENCHMARKS[selectedBenchmark] ?? PMS_BENCHMARKS["BSE 500 TRI"];
  const colSpan = 13;
  const trayVisible = compare.selectedIds.length > 0;

  if (home)
    return (
      <PmsHome
        views={LAUNCH} total={filteredStrategies.length} loading={strategiesLoading} asOf={asOf}
        approaches={approachOptions} approach={categoryFilter} setApproach={setCategoryFilter}
        benchmarks={Object.keys(PMS_BENCHMARKS)} benchmark={selectedBenchmark} setBenchmark={setSelectedBenchmark}
        recCount={fhRecCount} recommended={isRecommended}
        toggleRec={() => setCategoryFilter(isRecommended ? "all" : "fh-recommended")}
        query={search} setQuery={setSearch} onSearch={() => search.trim() && router.push(`?q=${encodeURIComponent(search.trim())}`)}
        onReset={clearFilters}
      />
    );

  return (
    <div className={`space-y-4 ${trayVisible ? "pb-[88px]" : ""}`}>
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3.5 border-b border-[#E5E5E5] dark:border-[#2B3644]">
        <div>
          {params.get("full") === "1" && (
            <a
              href="/backoffice/pms"
              className="mb-1.5 inline-flex items-center gap-1 text-[13px] font-medium text-[#1A73E8] dark:text-[#8AB8FF] hover:underline"
            >
              <span aria-hidden>←</span> All views
            </a>
          )}
          <div className="flex items-center gap-2">
            <h1 className="text-[20px] font-medium text-[#181818] dark:text-[#EDF2F7] tracking-tight leading-snug">
              PMS Performance &amp; Strategy Tracker
            </h1>
            <span className="text-[11px] font-mono px-1.5 py-0.5 rounded bg-[#F3F3F3] dark:bg-[#171E27] border border-[#E5E5E5] dark:border-[#2B3644] text-[#706E6B] dark:text-[#A8B4C4]">
              APMI Standard
            </span>
          </div>
        </div>

        <div className={`flex items-center gap-1.5 self-start sm:self-auto ${home ? "hidden" : ""}`}>
          <button
            type="button"
            disabled={compare.selectedIds.length < 2}
            onClick={compare.openCompare}
            className="terminal-btn-accent text-[12px] py-1 px-3 disabled:opacity-40"
          >
            Compare{compare.selectedIds.length ? ` (${compare.selectedIds.length})` : ""}
          </button>
        </div>
      </div>

      <div className="space-y-3">
        {error && (
          <div className="terminal-panel p-3 border border-[#B42332]/30 bg-[#B42332]/5 text-[#B42332] dark:text-[#FF7D86] text-[12px]">
            {error}
          </div>
        )}
        <div className="terminal-panel relative z-50 p-3 space-y-3">
          {/* Top row: Primary Search, Categorization & Provenance */}
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 pb-2.5 border-b border-[#E5E5E5]/70 dark:border-[#2B3644]/70">
            <div className="flex flex-wrap items-center gap-3 flex-1">
              <div className="relative flex-1 min-w-[220px] max-w-xs">
                <input
                  type="text"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search PMS provider, strategy or manager…"
                  className="terminal-input w-full text-[12px] py-1.5 pl-3 pr-7"
                />
                {search && (
                  <button
                    type="button"
                    onClick={() => setSearch("")}
                    className="absolute right-2 top-1/2 -translate-y-1/2 text-[11px] text-[#706E6B] hover:text-[#181818] dark:hover:text-[#EDF2F7] cursor-pointer"
                    title="Clear search"
                  >
                    ✕
                  </button>
                )}
              </div>

              <select
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
                className="terminal-input text-[12px] py-1.5 px-2.5 font-medium"
              >
                <option value="all">All Approaches</option>
                <option value="fh-recommended">★ FH Recommended ({fhRecCount})</option>
                {approachOptions.map((opt) => (
                  <option key={opt} value={opt}>
                    {opt}
                  </option>
                ))}
              </select>

              <button
                type="button"
                onClick={() => setCategoryFilter(categoryFilter === "fh-recommended" ? "all" : "fh-recommended")}
                className={`text-[12px] py-1.5 px-3 flex items-center gap-1.5 font-medium transition cursor-pointer rounded-lg ${categoryFilter === "fh-recommended" ? "terminal-btn-accent shadow-sm" : "terminal-btn text-[#0176D3] dark:text-[#1B96FF]"
                  }`}
              >
                <span className="text-[12px]">★</span>
                <span>FH Recommended ({fhRecCount})</span>
              </button>

              {filtersActive && (
                <button
                  type="button"
                  onClick={clearFilters}
                  className="text-[11px] font-medium text-[#706E6B] dark:text-[#A8B4C4] hover:text-[#B42332] dark:hover:text-[#FF7D86] underline py-1 px-2 cursor-pointer transition"
                >
                  Clear filters
                </button>
              )}
            </div>

            <div className="text-[11px] text-[#706E6B] dark:text-[#A8B4C4] font-mono shrink-0 text-left md:text-right flex md:flex-col items-center md:items-end justify-between md:justify-center gap-2 md:gap-0.5">
              <div>{asOf ? `As of ${formatISTDate(asOf)}` : "As-of date not in this APMI snapshot"}</div>
              <div>
                Source:{" "}
                <a
                  href="https://www.apmiindia.org"
                  target="_blank"
                  rel="noreferrer"
                  className="underline hover:text-[#181818] dark:hover:text-[#EDF2F7]"
                >
                  APMI Disclosures ↗
                </a>
              </div>
            </div>
          </div>

          {/* Bottom row: Benchmark & Scoring controls on left, Tools & Actions on right */}
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-2.5">
            {/* Group 1: Benchmarking & Scoring Framework */}
            <div className="flex flex-wrap items-center gap-3">
              <div className="flex items-center gap-1.5 bg-[#F0F3F6] dark:bg-[#1A2332] px-2.5 py-1.5 rounded-lg border border-[#E5E5E5] dark:border-[#2B3644]">
                <span className="text-[11px] font-semibold text-[#706E6B] dark:text-[#A8B4C4] uppercase tracking-wider">Benchmark:</span>
                <select
                  value={selectedBenchmark}
                  onChange={(e) => setSelectedBenchmark(e.target.value)}
                  className="bg-transparent text-[11.5px] font-bold text-[#0176D3] dark:text-[#1B96FF] focus:outline-none cursor-pointer pr-1"
                  title="Change comparison benchmark for real-time dynamic score recalculation"
                >
                  {Object.keys(PMS_BENCHMARKS).map((b) => (
                    <option key={b} value={b} className="bg-white dark:bg-[#10151C] text-[#181818] dark:text-[#EDF2F7]">
                      {b}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {/* Group 2: Tools, Strategy Settings & Document Upload */}
            <div className="flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={() => {
                  setMethodologyStrategy(null);
                  setMethodologyModalOpen(true);
                }}
                className="!hidden terminal-btn text-[12px] py-1.5 px-3 flex items-center gap-1.5 font-medium cursor-pointer"
                title="Inspect step-by-step mathematical calculations and methodology formulas"
              >
                <span>📐 Live Formulas</span>
              </button>

              <button
                type="button"
                onClick={() => setMatrixModalOpen(true)}
                className="!hidden terminal-btn text-[12px] py-1.5 px-3 flex items-center gap-1.5 font-medium cursor-pointer"
                title="View data availability & screening matrix for the 9 curated PMS strategies"
              >
                <span>📊 9 Strategies Matrix</span>
              </button>

              <div className="relative">
                <button
                  type="button"
                  aria-haspopup="true"
                  aria-expanded={pmsRecDropdownOpen}
                  onClick={() => setPmsRecDropdownOpen((v) => !v)}
                  className="terminal-btn text-[12px] py-1.5 px-2.5 flex items-center gap-1.5 cursor-pointer"
                  title="Settings & manage FH Recommended PMS strategies"
                >
                  <span>⚙ Settings</span>
                  <span className="text-[10px] font-mono">▾</span>
                </button>
                {pmsRecDropdownOpen && (
                  <>
                    <div className="fixed inset-0 z-40" onClick={() => setPmsRecDropdownOpen(false)} />
                    <div className="absolute left-0 sm:left-auto sm:right-0 top-full mt-1.5 w-80 sm:w-96 rounded-xl bg-white dark:bg-[#10151C] border border-[#E5E5E5] dark:border-[#2B3644] p-3.5 shadow-2xl z-50 space-y-3 text-left">
                      <DropdownClose onClose={() => setPmsRecDropdownOpen(false)} />
                      <div className="flex items-center justify-between border-b border-[#E5E5E5] dark:border-[#2B3644] pb-2">
                        <span className="text-[12px] font-semibold text-[#181818] dark:text-[#EDF2F7]">
                          ★ FH Recommended PMS Strategies ({Object.keys(rec.pmsMap).length})
                        </span>
                        <button type="button" onClick={() => setPmsRecDropdownOpen(false)} className="text-[#706E6B] dark:text-[#A8B4C4] text-xs">
                          ✕
                        </button>
                      </div>
                      <div className="text-[11px] text-[#706E6B] dark:text-[#A8B4C4]">
                        Add APMI Strategy ID to mark as recommended, or click Remove.
                      </div>
                      <div className="flex gap-1.5">
                        <input
                          type="text"
                          placeholder="APMI ID (e.g. 174)"
                          value={newPmsId}
                          onChange={(e) => setNewPmsId(e.target.value)}
                          className="terminal-input text-[11px] py-1 px-2 font-mono w-28 shrink-0"
                        />
                        <input
                          type="text"
                          placeholder="Strategy name (optional)"
                          value={newPmsName}
                          onChange={(e) => setNewPmsName(e.target.value)}
                          className="terminal-input text-[11px] py-1 px-2 flex-1"
                        />
                        <button
                          type="button"
                          onClick={async () => {
                            if (!newPmsId.trim()) return;
                            await rec.addPms(newPmsId.trim(), newPmsName.trim() || undefined);
                            setNewPmsId("");
                            setNewPmsName("");
                          }}
                          className="terminal-btn-accent text-[11px] py-1 px-3 shrink-0"
                        >
                          + Add
                        </button>
                      </div>
                      <div className="max-h-48 overflow-y-auto space-y-1 divide-y divide-[#E5E5E5]/40 dark:divide-[#2B3644]/40">
                        {Object.entries(rec.pmsMap).map(([id, name]) => (
                          <div key={id} className="pt-1.5 flex items-center justify-between gap-2 text-[11px]">
                            <div className="truncate">
                              <span className="font-mono text-[#0176D3] dark:text-[#1B96FF] font-medium mr-1.5">#{id}</span>
                              <span className="text-[#181818] dark:text-[#EDF2F7] truncate">{name}</span>
                            </div>
                            <button
                              type="button"
                              onClick={() => rec.removePms(id)}
                              className="text-[10px] text-[#B42332] dark:text-[#FF7D86] hover:underline shrink-0 cursor-pointer"
                            >
                              Remove
                            </button>
                          </div>
                        ))}
                      </div>
                      <div className="pt-2 border-t border-[#E5E5E5] dark:border-[#2B3644] text-[11px] flex justify-between items-center">
                        <Link href="/backoffice/settings/recommended" className="text-[#0176D3] dark:text-[#1B96FF] hover:underline font-medium">
                          Manage Recommendations →
                        </Link>
                        <span className="text-[10px] text-[#706E6B] dark:text-[#A8B4C4]">Saves live across terminal</span>
                      </div>
                    </div>
                  </>
                )}
              </div>

              <button
                type="button"
                onClick={() => setDocModalOpen(true)}
                className="!hidden rounded-lg bg-[#0176D3] text-white px-3.5 py-1.5 text-[12px] font-semibold hover:opacity-90 flex items-center gap-1.5 cursor-pointer shadow-sm transition"
                title="Upload client portfolio report, factsheet or WealthSpectrum PDF"
              >
                <span>Upload PMS Document</span>
              </button>
            </div>
          </div>
        </div>


        {!home && isRecommended && (
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 px-1">
            <div className="flex items-center gap-1 bg-[#F0F3F6] dark:bg-[#202936] p-0.5 rounded border border-[#E5E5E5] dark:border-[#2B3644]">
              <button
                type="button"
                onClick={() => setFhSubTab("returns")}
                className={`text-[11px] font-medium py-1 px-2.5 rounded transition cursor-pointer ${fhSubTab === "returns"
                  ? "bg-white dark:bg-[#10151C] text-[#181818] dark:text-[#EDF2F7] shadow-sm"
                  : "text-[#706E6B] dark:text-[#A8B4C4] hover:text-[#181818] dark:hover:text-[#EDF2F7]"
                  }`}
              >
                Returns Comparison vs Benchmark
              </button>
              <button
                type="button"
                onClick={() => setFhSubTab("details")}
                className={`text-[11px] font-medium py-1 px-2.5 rounded transition cursor-pointer ${fhSubTab === "details"
                  ? "bg-white dark:bg-[#10151C] text-[#181818] dark:text-[#EDF2F7] shadow-sm"
                  : "text-[#706E6B] dark:text-[#A8B4C4] hover:text-[#181818] dark:hover:text-[#EDF2F7]"
                  }`}
              >
                Fund Details &amp; Structure
              </button>
            </div>
            <span className="text-[11px] text-[#706E6B] dark:text-[#A8B4C4] font-mono">
              Click any fund to inspect complete factsheet &amp; history
            </span>
          </div>
        )}

        <div className={`terminal-panel overflow-hidden ${home ? "hidden" : ""}`}>
          <div className="px-3 py-2 border-b border-[#E5E5E5] dark:border-[#2B3644] text-[11px] text-[#706E6B] dark:text-[#A8B4C4] font-mono flex flex-wrap items-center justify-between gap-2">
            <span>
              {filteredStrategies.length === 0
                ? "No strategies match the current filters"
                : `Showing ${from}–${to} of ${filteredStrategies.length.toLocaleString("en-IN")}`}
              {filteredStrategies.length !== strategies.length ? ` matching · ${strategies.length.toLocaleString("en-IN")} total` : filteredStrategies.length === 0 ? "" : " strategies"}
            </span>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                className="terminal-btn text-[11px] py-0.5 px-2"
                disabled={safePage <= 0}
                onClick={() => setPage((p) => Math.max(0, p - 1))}
              >
                Previous
              </button>
              <span>
                Page {safePage + 1} / {pageCount}
              </span>
              <button
                type="button"
                className="terminal-btn text-[11px] py-0.5 px-2"
                disabled={safePage >= pageCount - 1}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
              </button>
            </div>
          </div>
          <div className="overflow-x-auto overflow-y-auto max-h-[calc(100vh-270px)] min-h-[420px]">
            <table className="terminal-table">
              <thead className="sticky top-0 z-10 bg-[#F3F3F3] dark:bg-[#171E27]">
                {isRecommended ? (
                  fhSubTab === "returns" ? (
                    <tr>
                      <th className="w-[40px]" aria-label="Compare" />
                      <th className="w-[5%] text-center">SR</th>
                      <SortHeader label="PMS" column="name" sortKey={sortKey} sortDir={sortDir} onSort={handleSort} />
                      <SortHeader label="1M" column="return_1m" sortKey={sortKey} sortDir={sortDir} onSort={handleSort} align="right" metric="ret_1m" meta={meta?.ret_1m ?? meta?._default} />
                      <th className="text-right">
                        <div className="inline-flex items-center justify-end">
                          <span>3M</span>
                          <InfoTip metric="ret_3m" meta={meta?.ret_3m ?? meta?._default} />
                        </div>
                      </th>
                      <th className="text-right">
                        <div className="inline-flex items-center justify-end">
                          <span>6M</span>
                          <InfoTip metric="ret_6m" meta={meta?.ret_6m ?? meta?._default} />
                        </div>
                      </th>
                      <SortHeader label="1Y" column="return_1y" sortKey={sortKey} sortDir={sortDir} onSort={handleSort} align="right" metric="ret_1y" meta={meta?.ret_1y ?? meta?._default} />
                      <SortHeader label="3Y" column="return_3y" sortKey={sortKey} sortDir={sortDir} onSort={handleSort} align="right" metric="cagr_3y" meta={meta?.cagr_3y ?? meta?._default} />
                      <th className="text-right">
                        <div className="inline-flex items-center justify-end">
                          <span>Since Inception</span>
                          <InfoTip metric="ret_si" meta={meta?.ret_si ?? meta?._default} />
                        </div>
                      </th>
                      <SortHeader label="FH Score" column="score" sortKey={sortKey} sortDir={sortDir} onSort={handleSort} align="right" />
                      <th className="text-center cursor-pointer hover:underline" onClick={() => { setMethodologyStrategy(null); setMethodologyModalOpen(true); }} title="Click to view methodology">FH Rating</th>
                      <th>FH Signal</th>
                      <th>Benchmark</th>
                    </tr>
                  ) : (
                    <tr>
                      <th className="w-[40px]" aria-label="Compare" />
                      <th className="w-[5%] text-center">SR</th>
                      <SortHeader label="PMS" column="name" sortKey={sortKey} sortDir={sortDir} onSort={handleSort} />
                      <th>Type</th>
                      <SortHeader label="AUM" column="aum" sortKey={sortKey} sortDir={sortDir} onSort={handleSort} align="right" metric="aum" meta={meta?.aum ?? meta?._default} />
                      <th className="text-right">Min Investment</th>
                      <th>Inception</th>
                      <th>Principal Officer</th>
                      <SortHeader label="FH Score" column="score" sortKey={sortKey} sortDir={sortDir} onSort={handleSort} align="right" />
                      <th className="text-center cursor-pointer hover:underline" onClick={() => { setMethodologyStrategy(null); setMethodologyModalOpen(true); }} title="Click to view methodology">FH Rating</th>
                      <th>FH Signal</th>
                      <th>Benchmark</th>
                    </tr>
                  )
                ) : (
                  <tr>
                    <th className="w-[40px]" aria-label="Compare" />
                    <SortHeader label="Provider / Strategy" column="name" sortKey={sortKey} sortDir={sortDir} onSort={handleSort} />
                    <th>Approach</th>
                    <SortHeader label="AUM (₹ Cr)" column="aum" sortKey={sortKey} sortDir={sortDir} onSort={handleSort} align="right" metric="aum" meta={meta?.aum ?? meta?._default} />
                    <SortHeader label="1M Return" column="return_1m" sortKey={sortKey} sortDir={sortDir} onSort={handleSort} align="right" metric="ret_1m" meta={meta?.ret_1m ?? meta?._default} />
                    <SortHeader label="1Y Return" column="return_1y" sortKey={sortKey} sortDir={sortDir} onSort={handleSort} align="right" metric="ret_1y" meta={meta?.ret_1y ?? meta?._default} />
                    <SortHeader label="3Y CAGR" column="return_3y" sortKey={sortKey} sortDir={sortDir} onSort={handleSort} align="right" metric="cagr_3y" meta={meta?.cagr_3y ?? meta?._default} />
                    <SortHeader label="Since Inception" column="return_si" sortKey={sortKey} sortDir={sortDir} onSort={handleSort} align="right" metric="ret_si" meta={meta?.ret_si ?? meta?._default} />
                    <SortHeader label="Inception · Track" column="track" sortKey={sortKey} sortDir={sortDir} onSort={handleSort} />
                    <SortHeader label="FH Score" column="score" sortKey={sortKey} sortDir={sortDir} onSort={handleSort} align="right" />
                    <th className="text-center cursor-pointer hover:underline" onClick={() => { setMethodologyStrategy(null); setMethodologyModalOpen(true); }} title="Click to view methodology">FH Rating</th>
                    <th>FH Signal</th>
                    <th>Benchmark</th>
                  </tr>
                )}
              </thead>
              <tbody>
                {strategiesLoading ? (
                  <tr>
                    <td colSpan={colSpan} className="py-8 text-center text-[#706E6B] dark:text-[#A8B4C4]">
                      Loading PMS strategies…
                    </td>
                  </tr>
                ) : filteredStrategies.length === 0 ? (
                  <tr>
                    <td colSpan={colSpan} className="py-8 text-center text-[#706E6B] dark:text-[#A8B4C4]">
                      No PMS strategies found matching query.
                    </td>
                  </tr>
                ) : (
                  <>
                    {bench && (!isRecommended || fhSubTab === "returns") && (
                      <tr className="bg-[#E8F0FE] dark:bg-[#1A2332] font-medium" data-testid="benchmark-row">
                        <td />
                        {isRecommended && <td />}
                        <td>
                          {bench.name}
                          <div className="text-[11px] font-normal text-[#706E6B] dark:text-[#A8B4C4]">Benchmark · APMI</div>
                        </td>
                        {!isRecommended && <><td>{bench.category}</td><td className="text-right">—</td></>}
                        {(isRecommended
                          ? [bench.return_1m, bench.return_3m, bench.return_6m, bench.return_1y, bench.return_3y]
                          : [bench.return_1m, bench.return_1y, bench.return_3y]
                        ).map((v, i) => (
                          <td key={i} className="text-right">{v == null ? "—" : <SignedValue value={v} unit="%" />}</td>
                        ))}
                        <td className="text-right" title="APMI reports the benchmark since inception separately for each strategy">—</td>
                        <td colSpan={isRecommended ? 4 : 5} />
                      </tr>
                    )}
                    {pageRows.map((s, idx) => {
                      const warning = pmsReturnWarning(s);
                      const approach = normalizeApproach(s.investment_approach || s.strategy_type) || "—";
                      const rowKey = `${s.ia_id || s.strategy_name}-${s.provider_name}-${s.service_type || ""}-${idx}`;
                      const cid = pmsCompareId(s);
                      const checked = compare.selectedIds.includes(cid);
                      const capped = !checked && compare.maxSelected;
                      return (
                        <tr
                          key={rowKey}
                          className="cursor-pointer"
                          onClick={() => setSelectedStrategy(s)}
                        >
                          <td className="w-[40px] text-center align-middle" onClick={(e) => e.stopPropagation()}>
                            <input
                              type="checkbox"
                              checked={checked}
                              disabled={capped}
                              title={capped ? "Max 4 to compare" : undefined}
                              aria-label={`Compare ${s.strategy_name}`}
                              className="h-4 w-4 accent-[#0176D3]"
                              onChange={() => compare.toggle(cid, s.strategy_name)}
                            />
                          </td>
                          {isRecommended && (
                            <td className="text-center font-mono text-[11px] text-[#706E6B] dark:text-[#A8B4C4]">
                              {safePage * PAGE_SIZE + idx + 1}
                            </td>
                          )}

                          <td>
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation();
                                setSelectedStrategy(s);
                              }}
                              className="text-left font-medium text-[#0176D3] dark:text-[#1B96FF] hover:underline focus:outline-none transition group cursor-pointer block leading-snug"
                            >
                              <span className="group-hover:opacity-90">{s.strategy_name}</span>
                            </button>
                            <div className="text-[11px] text-[#706E6B] dark:text-[#A8B4C4] mt-0.5 flex items-center gap-1.5 flex-wrap">
                              <span className="inline-flex items-center gap-1.5">
                                <PmsLogo firm={s.provider_name} className="h-5 min-w-5 max-w-[4rem] text-[8px]" />
                                {normalizeProviderName(s.provider_name) || s.provider_name}
                              </span>
                              {isStrategyRecommended(s) && !isRecommended && (
                                <button
                                  type="button"
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    if (s.ia_id) rec.togglePms(s.ia_id, s.strategy_name);
                                  }}
                                  title="Click to toggle FH Recommended status"
                                  className="text-[9px] font-mono px-1 py-0.2 rounded bg-[#0176D3] text-white dark:bg-[#1B96FF] dark:text-[#10151C] font-medium hover:opacity-80 cursor-pointer"
                                >
                                  ★ FH Rec
                                </button>
                              )}
                              {warning && (
                                <span className="text-[9px] font-mono px-1 py-0.2 rounded bg-[#B45309]/10 text-[#B45309] dark:text-[#FBBF24] border border-[#B45309]/20" title={warning}>
                                  Outlier
                                </span>
                              )}
                            </div>
                          </td>

                          {isRecommended ? (
                            fhSubTab === "returns" ? (
                              <>
                                <td className="text-right">
                                  <ReturnCell value={s.return_1m_pct} warning={pmsCellReturnWarning("1m", s.return_1m_pct)} horizon="1m" strategy={s} />
                                </td>
                                <td className="text-right">
                                  <ReturnCell value={s.return_3m_pct} warning={pmsCellReturnWarning("3m", s.return_3m_pct)} horizon="3m" strategy={s} />
                                </td>
                                <td className="text-right">
                                  <ReturnCell value={s.return_6m_pct} warning={pmsCellReturnWarning("6m", s.return_6m_pct)} horizon="6m" strategy={s} />
                                </td>
                                <td className="text-right">
                                  <ReturnCell value={s.return_1y_pct} warning={pmsCellReturnWarning("1y", s.return_1y_pct)} horizon="1y" strategy={s} />
                                </td>
                                <td className="text-right">
                                  <ReturnCell value={s.return_3y_cagr_pct} warning={pmsCellReturnWarning("3y", s.return_3y_cagr_pct) ?? warning} horizon="3y" strategy={s} />
                                </td>
                                <td className="text-right font-medium">
                                  <ReturnCell value={s.return_since_inception_pct} warning={pmsCellReturnWarning("si", s.return_since_inception_pct)} horizon="si" strategy={s} />
                                </td>
                                <td
                                  className="text-center font-bold tabular-nums cursor-pointer hover:bg-[#F2F4F7] dark:hover:bg-[#202936] transition"
                                  onClick={() => {
                                    setMethodologyStrategy(s);
                                    setMethodologyModalOpen(true);
                                  }}
                                  title="Click to view step-by-step formula and live calculations"
                                >
                                  {s.fh_score != null ? (
                                    <span className="text-[#181818] dark:text-[#EDF2F7]">
                                      {s.fh_score} <span className="text-[10px] font-normal text-[#706E6B] dark:text-[#A8B4C4]">/ 100</span>
                                    </span>
                                  ) : (
                                    <span className="text-terminal-secondary">—</span>
                                  )}
                                </td>
                                <td
                                  className="text-center font-bold text-[#B45309] dark:text-[#FBBF24] text-[12px] cursor-pointer hover:bg-[#F2F4F7] dark:hover:bg-[#202936] transition"
                                  onClick={() => {
                                    setMethodologyStrategy(s);
                                    setMethodologyModalOpen(true);
                                  }}
                                  title="Click to view ranking methodology & formula breakdown"
                                >
                                  <span title={s.fh_rating != null ? undefined : "Not rated: too little disclosed data (returns, AUM or track record) to compute the FH score."}>{s.fh_rating != null ? `★ ${s.fh_rating}/5` : "—"}</span>
                                </td>
                                <td className="whitespace-nowrap">
                                  <button
                                    type="button"
                                    onClick={() => {
                                      setMethodologyStrategy(s);
                                      setMethodologyModalOpen(true);
                                    }}
                                    className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-bold cursor-pointer transition hover:opacity-85 ${s.fh_signal === "Buy"
                                      ? "bg-[#ECFDF3] text-[#027A48] dark:bg-[#0C2B28] dark:text-[#75E1CE] border border-[#A6F4C5] dark:border-[#124B3F]"
                                      : s.fh_signal === "Hold"
                                        ? "bg-[#FFFAEB] text-[#B54708] dark:bg-[#2D2006] dark:text-[#FDB022] border border-[#FEDF89] dark:border-[#4E370B]"
                                        : s.fh_signal === "Sell"
                                          ? "bg-[#FEF3F2] text-[#B42318] dark:bg-[#331114] dark:text-[#FDA29B] border border-[#FECDCA] dark:border-[#7A271A]"
                                          : "bg-[#F2F4F7] text-[#475467] dark:bg-[#1D2939] dark:text-[#98A2B3] border border-[#D0D5DD] dark:border-[#344054]"
                                      }`}
                                    title={s.fh_signal_reasons && s.fh_signal_reasons.length > 0 ? s.fh_signal_reasons.join(" • ") : undefined}
                                  >
                                    <span className="h-1 w-1 rounded-full bg-current" />
                                    {s.fh_signal || "Needs review"}
                                  </button>
                                </td>
                                <td className="text-[12px] text-[#706E6B] dark:text-[#A8B4C4] font-medium">{selectedBenchmark}</td>
                              </>
                            ) : (
                              <>
                                <td className="text-[#706E6B] dark:text-[#A8B4C4]">{approach}</td>
                                <td className="text-right font-medium text-[#181818] dark:text-[#EDF2F7] font-mono">
                                  {formatCrore(s.aum_crore)}
                                </td>
                                <td className="text-right text-[#706E6B] dark:text-[#A8B4C4] font-mono">
                                  {s.min_investment || "₹50,00,000"}
                                </td>
                                <td className="text-[12px] text-[#706E6B] dark:text-[#A8B4C4]">
                                  <span title={s.inception_date ? undefined : "Inception date not given in the APMI monthly filing."}>{s.inception_date || "Not in APMI filing"}</span>
                                </td>
                                <td className="text-[12px]">
                                  {s.principal_officer ? (
                                    <button
                                      type="button"
                                      onClick={() => { setManagerProvider(s.provider_name); setSelectedManager(s.principal_officer as string); }}
                                      className="text-left font-medium text-[#0176D3] dark:text-[#1B96FF] hover:underline focus:outline-none transition cursor-pointer"
                                      title="Open manager profile"
                                    >
                                      {s.principal_officer}
                                    </button>
                                  ) : (
                                    <span className="text-[#181818] dark:text-[#EDF2F7]">—</span>
                                  )}
                                </td>
                                <td
                                  className="text-center font-bold tabular-nums cursor-pointer hover:bg-[#F2F4F7] dark:hover:bg-[#202936] transition"
                                  onClick={() => {
                                    setMethodologyStrategy(s);
                                    setMethodologyModalOpen(true);
                                  }}
                                  title="Click to view step-by-step formula and live calculations"
                                >
                                  {s.fh_score != null ? (
                                    <span className="text-[#181818] dark:text-[#EDF2F7]">
                                      {s.fh_score} <span className="text-[10px] font-normal text-[#706E6B] dark:text-[#A8B4C4]">/ 100</span>
                                    </span>
                                  ) : (
                                    <span className="text-terminal-secondary">—</span>
                                  )}
                                </td>
                                <td
                                  className="text-center font-bold text-[#B45309] dark:text-[#FBBF24] text-[12px] cursor-pointer hover:bg-[#F2F4F7] dark:hover:bg-[#202936] transition"
                                  onClick={() => {
                                    setMethodologyStrategy(s);
                                    setMethodologyModalOpen(true);
                                  }}
                                  title="Click to view ranking methodology & formula breakdown"
                                >
                                  <span title={s.fh_rating != null ? undefined : "Not rated: too little disclosed data (returns, AUM or track record) to compute the FH score."}>{s.fh_rating != null ? `★ ${s.fh_rating}/5` : "—"}</span>
                                </td>
                                <td className="whitespace-nowrap">
                                  <button
                                    type="button"
                                    onClick={() => {
                                      setMethodologyStrategy(s);
                                      setMethodologyModalOpen(true);
                                    }}
                                    className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-bold cursor-pointer transition hover:opacity-85 ${s.fh_signal === "Buy"
                                      ? "bg-[#ECFDF3] text-[#027A48] dark:bg-[#0C2B28] dark:text-[#75E1CE] border border-[#A6F4C5] dark:border-[#124B3F]"
                                      : s.fh_signal === "Hold"
                                        ? "bg-[#FFFAEB] text-[#B54708] dark:bg-[#2D2006] dark:text-[#FDB022] border border-[#FEDF89] dark:border-[#4E370B]"
                                        : s.fh_signal === "Sell"
                                          ? "bg-[#FEF3F2] text-[#B42318] dark:bg-[#331114] dark:text-[#FDA29B] border border-[#FECDCA] dark:border-[#7A271A]"
                                          : "bg-[#F2F4F7] text-[#475467] dark:bg-[#1D2939] dark:text-[#98A2B3] border border-[#D0D5DD] dark:border-[#344054]"
                                      }`}
                                    title={s.fh_signal_reasons && s.fh_signal_reasons.length > 0 ? s.fh_signal_reasons.join(" • ") : undefined}
                                  >
                                    <span className="h-1 w-1 rounded-full bg-current" />
                                    {s.fh_signal || "Needs review"}
                                  </button>
                                </td>
                                <td className="text-[12px] text-[#706E6B] dark:text-[#A8B4C4] font-medium">{selectedBenchmark}</td>
                              </>
                            )
                          ) : (
                            <>
                              <td className="text-[#706E6B] dark:text-[#A8B4C4]">{approach}</td>
                              <td className="text-right font-medium text-[#181818] dark:text-[#EDF2F7] font-mono">
                                {s.aum_crore != null && s.aum_crore > 0 ? (
                                  formatCrore(s.aum_crore)
                                ) : (
                                  <span className="text-[#706E6B] dark:text-[#A8B4C4] text-[11px] font-normal cursor-help" title="AUM not disclosed by manager in APMI filing">
                                    Not disclosed
                                  </span>
                                )}
                              </td>
                              <td className="text-right">
                                <ReturnCell value={s.return_1m_pct} warning={pmsCellReturnWarning("1m", s.return_1m_pct)} horizon="1m" strategy={s} />
                              </td>
                              <td className="text-right">
                                <ReturnCell value={s.return_1y_pct} warning={pmsCellReturnWarning("1y", s.return_1y_pct)} horizon="1y" strategy={s} />
                              </td>
                              <td className="text-right">
                                <ReturnCell value={s.return_3y_cagr_pct} warning={pmsCellReturnWarning("3y", s.return_3y_cagr_pct) ?? warning} horizon="3y" strategy={s} />
                              </td>
                              <td className="text-right">
                                <ReturnCell value={s.return_since_inception_pct} warning={pmsCellReturnWarning("si", s.return_since_inception_pct)} horizon="si" strategy={s} />
                              </td>
                              <td className="text-[12px] text-[#706E6B] dark:text-[#A8B4C4] whitespace-nowrap" title={s.inception_date ? undefined : "Inception date not given in the APMI monthly filing."}>
                                {pmsInceptionYears(s.inception_date) !== null ? (
                                  <>
                                    {formatISTDate(s.inception_date)}
                                    <span className="block text-[11px] tabular-nums">{pmsInceptionYears(s.inception_date)!.toFixed(1)} yrs</span>
                                  </>
                                ) : "Not in APMI filing"}
                              </td>
                              <td
                                className="text-center font-bold tabular-nums cursor-pointer hover:bg-[#F2F4F7] dark:hover:bg-[#202936] transition"
                                onClick={() => {
                                  setMethodologyStrategy(s);
                                  setMethodologyModalOpen(true);
                                }}
                                title={s.fh_signal_reasons && s.fh_signal_reasons.length > 0 ? s.fh_signal_reasons.join(" • ") : "Click to view step-by-step formula and live calculations"}
                              >
                                {s.fh_score != null ? (
                                  <span className="text-[#181818] dark:text-[#EDF2F7]">
                                    {s.fh_score} <span className="text-[10px] font-normal text-[#706E6B] dark:text-[#A8B4C4]">/ 100</span>
                                  </span>
                                ) : (
                                  <span className="text-terminal-secondary text-[11px] font-normal cursor-help" title={s.fh_signal_reasons && s.fh_signal_reasons.length > 0 ? s.fh_signal_reasons.join(" • ") : "Requires 3Y performance history to compute quantitative score"}>
                                    —
                                  </span>
                                )}
                              </td>
                              <td
                                className="text-center font-bold text-[#B45309] dark:text-[#FBBF24] text-[12px] cursor-pointer hover:bg-[#F2F4F7] dark:hover:bg-[#202936] transition"
                                onClick={() => {
                                  setMethodologyStrategy(s);
                                  setMethodologyModalOpen(true);
                                }}
                                title={s.fh_signal_reasons && s.fh_signal_reasons.length > 0 ? s.fh_signal_reasons.join(" • ") : "Click to view ranking methodology & formula breakdown"}
                              >
                                {s.fh_rating != null ? `★ ${s.fh_rating}/5` : (
                                  <span className="text-terminal-secondary text-[11px] font-normal cursor-help" title={s.fh_signal_reasons && s.fh_signal_reasons.length > 0 ? s.fh_signal_reasons.join(" • ") : "Requires 3Y performance history to compute rating"}>
                                    —
                                  </span>
                                )}
                              </td>
                              <td className="whitespace-nowrap">
                                <button
                                  type="button"
                                  onClick={() => {
                                    setMethodologyStrategy(s);
                                    setMethodologyModalOpen(true);
                                  }}
                                  className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-bold cursor-pointer transition hover:opacity-85 ${s.fh_signal === "Buy"
                                    ? "bg-[#ECFDF3] text-[#027A48] dark:bg-[#0C2B28] dark:text-[#75E1CE] border border-[#A6F4C5] dark:border-[#124B3F]"
                                    : s.fh_signal === "Hold"
                                      ? "bg-[#FFFAEB] text-[#B54708] dark:bg-[#2D2006] dark:text-[#FDB022] border border-[#FEDF89] dark:border-[#4E370B]"
                                      : s.fh_signal === "Sell"
                                        ? "bg-[#FEF3F2] text-[#B42318] dark:bg-[#331114] dark:text-[#FDA29B] border border-[#FECDCA] dark:border-[#7A271A]"
                                        : "bg-[#F2F4F7] text-[#475467] dark:bg-[#1D2939] dark:text-[#98A2B3] border border-[#D0D5DD] dark:border-[#344054]"
                                    }`}
                                  title={s.fh_signal_reasons && s.fh_signal_reasons.length > 0 ? s.fh_signal_reasons.join(" • ") : undefined}
                                >
                                  <span className="h-1 w-1 rounded-full bg-current" />
                                  {s.fh_signal || "Needs review"}
                                </button>
                              </td>
                              <td className="text-[12px] text-[#706E6B] dark:text-[#A8B4C4] font-medium">{selectedBenchmark}</td>
                            </>
                          )}
                        </tr>
                      );
                    })}

                  </>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <CompareTray
        labels={compare.selectedIds.map((id) => ({ id, name: compare.resolveLabel(id) }))}
        onRemove={compare.remove}
        onClear={compare.clear}
        onCompare={compare.openCompare}
      />
      <CompareView
        open={compare.compareOpen}
        type="pms"
        ids={compare.selectedIds}
        onClose={compare.closeCompare}
        onRemoveId={compare.remove}
        resolveLabel={compare.resolveLabel}
      />

      <PmsStrategyDrawer
        strategy={selectedStrategy}
        onClose={() => setSelectedStrategy(null)}
        onSelectSibling={(iaId) => {
          const next = strategies.find((s) => s.ia_id === iaId);
          if (next) setSelectedStrategy(next);
        }}
        onSelectManager={(name, provider) => {
          setSelectedStrategy(null);
          setManagerProvider(provider);
          setSelectedManager(name);
        }}
      />

      <PmsManagerDrawer
        managerName={selectedManager}
        provider={managerProvider}
        strategies={strategies}
        onClose={() => setSelectedManager(null)}
        onSelectStrategy={(st) => {
          setSelectedManager(null);
          setSelectedStrategy(st);
        }}
      />

      {docModalOpen && (
        <PmsDocumentModal
          onClose={() => setDocModalOpen(false)}
          onUploaded={() => { }}
        />
      )}

      {matrixModalOpen && (
        <PmsMatrixModal
          onClose={() => setMatrixModalOpen(false)}
        />
      )}

      {methodologyModalOpen && (
        <PmsMethodologyModal
          strategy={methodologyStrategy}
          initialBenchmark={selectedBenchmark}
          onClose={() => {
            setMethodologyModalOpen(false);
            setMethodologyStrategy(null);
          }}
          onBenchmarkChange={(b) => setSelectedBenchmark(b)}
        />
      )}
    </div>
  );
}

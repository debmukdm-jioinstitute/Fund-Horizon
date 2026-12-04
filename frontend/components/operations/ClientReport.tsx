"use client";

import React, { useEffect, useState } from "react";
import { API_URL, ApiError, resolveApiUrl } from "@/lib/api";

interface Row {
  name: string; folio: string; invested: number; investments: number; div_reinv: number; div_payout: number;
  units: number; nav: number; value: number; ann_ret: number; weight: number; abs_ret: number;
  isin?: string | null; code?: string | null; asset_class?: string; category?: string;
  from_date?: string; to_date?: string; days?: number | null; inst?: string; period?: string; flag?: string;
  flows?: [string, number][];
  fh_score?: number | null; fh_signal?: string | null; fh_recommended?: boolean;
  lead_n500_pct?: number | null; lead_n500_inr?: number | null;
}
interface Fact { source: string; items: { label: string; value: string }[] }
interface FileRes { name: string; kind: string; method: string; rows: number; flows: number; error?: string | null }
interface AllocItem { name: string; count: number; invested: number; value: number; gain: number; weight: number; abs_ret: number }
interface MatrixCell { idx: number; lead: number; val?: number; inr?: number }
interface MatrixRow {
  code?: string; name: string; period?: string; ret: number; invested?: number; value?: number;
  bench_key?: string; bench_label?: string; beaten: number; cells: Record<string, MatrixCell>;
}
interface CompareData {
  portfolio_xirr?: number | null; nifty50_xirr?: number; nifty500_xirr?: number; mid150_xirr?: number; small250_xirr?: number;
  ahead_inr_500?: number; ahead_inr_50?: number; indices_beaten?: number;
  primary_bench_key?: string; primary_bench_label?: string; primary_bench_ahead_inr?: number;
  benchmark_note?: string; total_invested?: number; total_value?: number;
  index_totals?: Record<string, MatrixCell>;
  index_rows?: { name: string; index: string; period: string; ret: number; idx: number; lead: number; inr: number }[];
  matrix_rows?: MatrixRow[];
}
interface RiskRow {
  code: string; name: string; category: string; value: number;
  cagr_3y?: number | null; cap_up_3y?: number | null; cap_down_3y?: number | null; cap_ratio_3y?: number | null;
  max_dd_3y?: number | null; max_dd_all?: number | null; history_years?: number | null;
  fh_score?: number | null; fh_signal?: string | null; recommended?: boolean; nav_date?: string | null; reason?: string;
}
interface Matrices {
  timeframe?: { inception_date?: string; valuation_date?: string; generated_at?: string; span_days?: number | null; summary?: string; live_nav_date?: string | null };
  asset_allocation?: AllocItem[];
  category_allocation?: AllocItem[];
  compare?: CompareData | null;
  risk_matrix?: RiskRow[];
  signals?: Record<string, number>;
  recommendations?: { title: string; body: string }[];
  stress_test?: { scenario: string; covered: string; change_inr: string; change_pct: string }[];
}
interface ClientInfo {
  name: string; date: string; arn: string; phone: string; email?: string; pan?: string; inception?: string; timeframe?: string;
}
interface Report {
  client: ClientInfo; audit_id?: string | null; xirr: number | null; rows: Row[]; factsheets: Fact[]; matrices?: Matrices | null;
  dashboard?: { table?: Record<string, unknown> } | null; source_files?: { id: string; name: string; kind: string; size: number }[]; attach_statements?: boolean;
}
interface HistoryItem { id: string; report_date: string; emailed_at: string | null; created_at: string }

export const PREVIEW_KEY = "fh-report-preview";
const NUM_COLS = ["invested", "investments", "div_reinv", "div_payout", "units", "nav", "value", "ann_ret"] as const;
const HEAD = [
  "#", "Scheme / Security", "Folio / A/c", "Period / Timeframe", "Total invested (A+B)", "Investments (A)",
  "Div. reinv. (B)", "Div. payout", "Units / Qty", "NAV / Price", "Market value", "Weight %", "Abs. ret %", "Ann. / XIRR %", "FH view", "",
];
const KIND_LABEL: Record<string, string> = {
  folio_wise: "Folio-wise valuation",
  transaction_wise: "Transaction-wise valuation",
  mf_summary: "MF summary report",
  mf_txn: "MF transaction report",
  cas: "CAS statement",
  pms: "PMS statement / factsheet",
  direct_equity: "Direct equity",
  cards: "Portfolio printout",
  ocr: "Scanned statement (OCR)",
  spreadsheet: "Spreadsheet / CSV",
  table_pdf: "Portfolio statement",
  text: "Statement text",
  factsheet: "Factsheet",
  password_required: "Password required",
  error: "Could not read",
};
const SIG_BADGE: Record<string, string> = {
  Buy: "bg-[#E7F5EB] text-[#147A3D] dark:bg-[#12301D] dark:text-[#6EE7A0]",
  Hold: "bg-[#FFF6E0] text-[#9A6700] dark:bg-[#332A10] dark:text-[#F5C451]",
  Sell: "bg-[#FDECEB] text-[#B42318] dark:bg-[#3B181B] dark:text-[#FF7D86]",
  "Needs review": "bg-[#F2F4F7] text-[#475467] dark:bg-[#242E3D] dark:text-[#9AA3B2]",
};

const inr = (v: number, d = 2) => v.toLocaleString("en-IN", { minimumFractionDigits: d, maximumFractionDigits: d });
const rsSigned = (v: number, d = 0) => `${v >= 0 ? "+" : "−"}₹${Math.abs(v).toLocaleString("en-IN", { minimumFractionDigits: d, maximumFractionDigits: d })}`;
const pctSigned = (v: number, d = 2) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(d)}%`;
const cell = "w-full rounded border border-[#E4E9EF] dark:border-[#2B3644] bg-white dark:bg-[#171E2A] px-1.5 py-1 text-[12.5px] tabular-nums";
const card = "rounded-[10px] border border-[#E4E9EF] dark:border-[#2B3644] bg-white dark:bg-[#171E2A]";
const btn = "inline-flex items-center gap-1.5 rounded-lg border border-[#E4E9EF] dark:border-[#2B3644] bg-white dark:bg-[#171E2A] px-3 py-1.5 text-[12.5px] font-semibold hover:border-[#006F64] disabled:opacity-40";
const btnPrimary = "inline-flex items-center gap-1.5 rounded-lg bg-[#006F64] px-3 py-1.5 text-[12.5px] font-semibold text-white hover:bg-[#00554D] disabled:opacity-40";
const hint = "text-[11.5px] font-normal text-[#667085] dark:text-[#9AA3B2]";

// Hover / keyboard-focus / tap popover with the full arithmetic behind a figure. Fixed-position so table scroll areas never clip it.
export function Ex({ title, lines, children, className = "" }: { title: string; lines: string[]; children: React.ReactNode; className?: string }) {
  const [pos, setPos] = useState<{ x: number; y: number; up: boolean } | null>(null);
  const show = (el: HTMLElement) => {
    const r = el.getBoundingClientRect();
    const up = r.bottom > window.innerHeight * 0.55;
    setPos({ x: Math.max(8, Math.min(r.left, window.innerWidth - 368)), y: up ? window.innerHeight - r.top + 6 : r.bottom + 6, up });
  };
  return (
    <span
      tabIndex={0}
      className={`cursor-help underline decoration-dotted decoration-[#98A2B3] underline-offset-2 ${className}`}
      onMouseEnter={(e) => show(e.currentTarget)}
      onMouseLeave={() => setPos(null)}
      onFocus={(e) => show(e.currentTarget)}
      onBlur={() => setPos(null)}
      onClick={(e) => (pos ? setPos(null) : show(e.currentTarget))}
    >
      {children}
      {pos && (
        <span
          role="tooltip"
          style={{ position: "fixed", left: pos.x, width: 360, maxWidth: "calc(100vw - 16px)", maxHeight: "60vh", ...(pos.up ? { bottom: pos.y } : { top: pos.y }) }}
          className="z-50 block overflow-y-auto rounded-lg border border-[#C9D2E3] bg-white p-3 text-left text-[12px] font-normal normal-case leading-snug tracking-normal text-[#172033] shadow-xl no-underline dark:border-[#2B3644] dark:bg-[#171E2A] dark:text-[#EDF1F6]"
        >
          <span className="block text-[12.5px] font-bold text-[#006F64] dark:text-[#75E1CE]">{title}</span>
          {lines.map((l, i) => <span key={i} className="mt-1 block whitespace-normal break-words tabular-nums">{l}</span>)}
        </span>
      )}
    </span>
  );
}

export async function call<T>(path: string, init: RequestInit = {}, blob = false): Promise<T> {
  const go = () => fetch(resolveApiUrl(`${API_URL}/api/backoffice/client-report${path}`), { credentials: "include", ...init });
  let res: Response;
  try { res = await go(); } catch {
    await new Promise((r) => setTimeout(r, 1500));
    try { res = await go(); } catch { throw new ApiError("Could not reach the server. Please try again in a few seconds.", 0); }
  }
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try { const j = await res.json(); if (typeof j.detail === "string") msg = j.detail; else if (Array.isArray(j.detail?.gates)) msg = j.detail.gates.slice(0, 3).map((g: { gate?: string; message?: string; row?: string }) => `${g.gate}: ${g.message}${g.row ? ` (${g.row})` : ""}`).join("; "); else if (Array.isArray(j.detail)) msg = j.detail.slice(0, 3).map((d: { loc?: unknown[]; msg?: string }) => `${(d.loc ?? []).slice(1).join(".")}: ${d.msg}`).join("; "); } catch { /* keep default */ }
    throw new ApiError(msg, res.status);
  }
  return (blob ? res.blob() : res.json()) as Promise<T>;
}

// Upload with real byte progress (fetch cannot report it). The server read that follows has no progress feed, so its bar is an
// estimate from file size, calibrated on the user's previous runs (seconds per MB, kept in localStorage).
type Prog = { phase: "upload" | "read" | "matrix"; loaded: number; total: number; files: number; t0: number; t1: number };
const SPM_KEY = "fh-parse-seconds-per-mb";
const readEst = (mb: number) => 3 + mb * (Number(localStorage.getItem(SPM_KEY)) || 5);
function postParse(fd: FormData, onUp: (loaded: number, total: number) => void, onSent: () => void): Promise<unknown> {
  return new Promise((ok, fail) => {
    const x = new XMLHttpRequest();
    x.open("POST", resolveApiUrl(`${API_URL}/api/backoffice/client-report/parse`));
    x.withCredentials = true; x.responseType = "json";
    x.upload.onprogress = (e) => e.lengthComputable && onUp(e.loaded, e.total);
    x.upload.onload = onSent;
    x.onload = () => (x.status >= 200 && x.status < 300 ? ok(x.response) : fail(new ApiError(typeof x.response?.detail === "string" ? x.response.detail : `Request failed (${x.status})`, x.status)));
    x.onerror = () => fail(new ApiError("Could not reach the server. Please try again in a few seconds.", 0));
    x.send(fd);
  });
}
const TRIVIA = [
  "India's first mutual fund, Unit Trust of India, was set up in 1963 by an Act of Parliament.",
  "The world's first mutual fund is traced to the Netherlands in 1774, when Abraham van Ketwich pooled investors' money.",
  "The Bombay Stock Exchange, founded in 1875, is Asia's oldest stock exchange.",
  "The Sensex has a base value of 100, set for the year 1978-79.",
  "The Nifty 50 started from a base value of 1,000 on 3 November 1995.",
  "Rule of 72: divide 72 by the yearly return to estimate the years needed to double your money. At 12 percent, about 6 years.",
  "XIRR is the single yearly rate that makes the present value of every dated investment and redemption add up to zero.",
  "Direct plans, with no distributor commission, have been offered by every fund house since 1 January 2013.",
  "Equity Linked Savings Schemes carry a 3 year lock-in, the shortest among the Section 80C tax-saving options.",
  "A monthly SIP of ₹10,000 growing at 12 percent a year for 20 years comes close to ₹1 crore.",
  "John Bogle launched the first index fund for ordinary investors in 1976.",
  "Private fund houses were allowed into Indian mutual funds in 1993; Kothari Pioneer was the first.",
  "India moved to T+1 settlement for all listed shares in January 2023, among the first large markets to do so.",
  "SEBI's riskometer grades every scheme on six levels, from Low to Very High.",
  "A Consolidated Account Statement gathers every folio under your PAN across all fund houses in one document.",
  "AMFI publishes the NAV of every mutual fund scheme on every business day.",
];
function Trivia({ t0, now }: { t0: number; now: number }) {
  const [start] = useState(() => Math.floor(Math.random() * TRIVIA.length));
  const i = (start + Math.floor((now - t0) / 7000)) % TRIVIA.length;
  return (
    <p className="mt-2 rounded-lg bg-[#F2F7F6] px-3 py-2 text-[12.5px] text-[#344054] dark:bg-[#1B2733] dark:text-[#C9D1DC]">
      <span className="font-semibold text-[#006F64] dark:text-[#5FC7BB]">Did you know? </span>{TRIVIA[i]}
    </p>
  );
}
function ProgressBar({ p }: { p: Prog }) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => { const t = setInterval(() => setNow(Date.now()), 250); return () => clearInterval(t); }, []);
  const mb = p.total / 1048576, el = (now - (p.phase === "upload" ? p.t0 : p.t1)) / 1000, est = readEst(mb);
  const up = p.total ? p.loaded / p.total : 0;
  const pct = Math.round(100 * (p.phase === "upload" ? 0.25 * up : p.phase === "read" ? 0.25 + 0.7 * Math.min(0.97, el / est) : 0.97));
  const left = p.phase === "upload" ? Math.max(1, Math.round((el / Math.max(up, 0.02)) * (1 - up) + est)) : Math.max(0, Math.round(est - el));
  const what = p.phase === "upload" ? `Uploading ${(p.loaded / 1048576).toFixed(1)} of ${mb.toFixed(1)} MB` : p.phase === "read" ? "Reading the statements and pulling every holding, transaction and NAV" : "Computing XIRR, allocation, benchmarks and risk matrices";
  return (
    <div className="mt-3">
      <div role="status" aria-live="polite">
        <div className="mb-1 flex flex-wrap items-baseline justify-between gap-x-3 text-[12.5px]">
          <span className="font-semibold">{what} · {p.files} file{p.files > 1 ? "s" : ""}</span>
          <span className="tabular-nums text-[#667085] dark:text-[#9AA3B2]">{pct}% · {left > 1 || p.phase === "upload" ? `about ${left} s left (estimate)` : "almost done"} · {Math.round(el)} s elapsed</span>
        </div>
        <div className="h-2 w-full overflow-hidden rounded-full bg-[#E4E9EF] dark:bg-[#2B3644]" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct}>
          <div className="h-full rounded-full bg-[#006F64] transition-[width] duration-300" style={{ width: `${pct}%` }} />
        </div>
      </div>
      <Trivia t0={p.t0} now={now} />
    </div>
  );
}

export default function ClientReport({ customerId, customerName }: { customerId?: string; customerName?: string }) {
  const [report, setReport] = useState<Report | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [prog, setProg] = useState<Prog | null>(null);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [warnings, setWarnings] = useState<string[]>([]);
  const [fileResults, setFileResults] = useState<FileRes[]>([]);
  const [password, setPassword] = useState("");
  const [pendingDash, setPendingDash] = useState<Report["dashboard"]>(null); // provider FY sheet uploaded before any holdings
  const [pendingFiles, setPendingFiles] = useState<File[]>([]);
  const [email, setEmail] = useState(true);
  const [history, setHistory] = useState<HistoryItem[]>([]);

  const loadHistory = () => {
    if (!customerId) { setHistory([]); return; }
    call<HistoryItem[]>(`/customers/${customerId}`).then(setHistory).catch(() => setHistory([]));
  };
  useEffect(loadHistory, [customerId]);

  const totals = (() => {
    const rows = report?.rows ?? [];
    const invested = rows.reduce((s, r) => s + r.invested, 0);
    const value = rows.reduce((s, r) => s + r.value, 0);
    return { invested, value, gain: value - invested, abs: invested ? (value / invested - 1) * 100 : 0 };
  })();

  const patchRow = (i: number, p: Partial<Row>) =>
    setReport((r) => r && { ...r, rows: r.rows.map((x, j) => (j === i ? { ...x, ...p } : x)) });

  const run = async (label: string, fn: () => Promise<void>) => {
    setBusy(label); setMsg(null);
    try { await fn(); } catch (e) { setMsg({ ok: false, text: e instanceof Error ? e.message : "Something went wrong." }); } finally { setBusy(null); setProg(null); }
  };

  const upload = (files: File[], mergeExisting = false) => files.length && run("parse", async () => {
    const fd = new FormData();
    files.forEach((f) => fd.append("files", f));
    if (password.trim()) fd.append("password", password.trim());
    const t0 = Date.now();
    setProg({ phase: "upload", loaded: 0, total: files.reduce((a, f) => a + f.size, 0) || 1, files: files.length, t0, t1: t0 });
    const d = await postParse(fd, (loaded, total) => setProg((p) => p && { ...p, loaded, total }), () => setProg((p) => p && { ...p, phase: "read", t1: Date.now() })) as Report & { warnings: string[]; file_results?: FileRes[] };
    const mb = files.reduce((a, f) => a + f.size, 0) / 1048576;
    setProg((p) => { if (p) localStorage.setItem(SPM_KEY, String(Math.min(30, Math.max(0.5, (Date.now() - p.t1) / 1000 / Math.max(mb, 0.2))))); return p && { ...p, phase: "matrix" }; });
    setWarnings(d.warnings ?? []);
    setFileResults(d.file_results ?? []);
    const needsPass = (d.file_results ?? []).some((f) => f.kind === "password_required");
    setPendingFiles(needsPass ? files : []);

    if (d.rows.length || d.factsheets.length) {
      if (mergeExisting && report) {
        const mergedRows = [...report.rows, ...d.rows];
        const existingSrc = new Set(report.factsheets.map((f) => f.source));
        const mergedFacts = [...report.factsheets, ...d.factsheets.filter((f) => !existingSrc.has(f.source))];
        const nextPayload: Report = {
          client: {
            ...report.client,
            name: report.client.name || d.client.name || customerName || "",
            date: report.client.date || d.client.date,
            inception: report.client.inception || d.client.inception || "",
            timeframe: report.client.timeframe || d.client.timeframe || "",
          },
          xirr: report.xirr ?? d.xirr,
          audit_id: d.audit_id ?? report.audit_id,
          rows: mergedRows,
          factsheets: mergedFacts,
          source_files: [...(report.source_files ?? []), ...(d.source_files ?? []).filter((f) => !(report.source_files ?? []).some((x) => x.id === f.id))],
          attach_statements: report.attach_statements ?? true,
          dashboard: report.dashboard?.table ? report.dashboard : (d.dashboard ?? report.dashboard ?? pendingDash),
        };
        const recomputed = await call<Report>("/analyze", {
          method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(nextPayload),
        });
        setReport(recomputed);
      } else {
        if (!d.client.name && customerName) d.client.name = customerName;
        setReport({ ...d, dashboard: d.dashboard ?? pendingDash });
      }
      const flowsTotal = (d.file_results ?? []).reduce((s, f) => s + (f.flows || 0), 0);
      setMsg({
        ok: true,
        text: `Scraped ${d.rows.length} holding(s)${flowsTotal ? ` and ${flowsTotal} dated transaction(s)` : ""}. XIRR and all investment matrices are ready below.`,
      });
    } else if (d.dashboard?.table) {
      if (report) {
        setReport(await call<Report>("/analyze", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...report, dashboard: d.dashboard }) }));
      } else setPendingDash(d.dashboard);
      setMsg({ ok: true, text: `Read the provider's FY history (${Object.keys(d.dashboard.table).length} years: PMS, stock and portfolio). ${report ? "Financial-year summary updated." : "Now upload the holdings statements."}` });
    } else if (needsPass) {
      setMsg({ ok: false, text: "This statement PDF is password-protected. Enter the PDF password above and click Unlock & parse." });
    } else {
      setMsg({ ok: false, text: "No fund statement rows found. Upload a CAS, folio-wise or transaction-wise valuation, ProAffluence/FundsIndia report, PMS statement, spreadsheet or scanned image." });
    }
  });

  const recompute = () => report && run("analyze", async () => {
    const d = await call<Report>("/analyze", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(report),
    });
    setReport(d);
    setMsg({ ok: true, text: "Recomputed XIRR, timeframe, benchmark comparison and risk matrices." });
  });

  const addBlankRow = () => {
    const empty: Row = {
      name: "New Fund / Security", folio: "-", invested: 0, investments: 0, div_reinv: 0, div_payout: 0,
      units: 0, nav: 0, value: 0, ann_ret: 0, weight: 0, abs_ret: 0, asset_class: "Mutual Fund", category: "", period: "",
    };
    if (!report) {
      setReport({
        client: { name: customerName ?? "", date: new Date().toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" }), arn: "345439", phone: "", inception: "", timeframe: "" },
        xirr: null, rows: [empty], factsheets: [], matrices: null,
      });
    } else {
      setReport({ ...report, rows: [...report.rows, empty] });
    }
  };

  // Hands the report to the live-preview tab (section ticks + download live there). Opened synchronously so popup blockers allow it.
  const download = () => {
    if (!report) return;
    const stash = (r: unknown) => { localStorage.setItem(PREVIEW_KEY, JSON.stringify(r)); return true; };
    try {
      try { stash(report); } catch { stash({ ...report, matrices: report.matrices && { ...report.matrices, charts: undefined } }); } // quota: backend rebuilds charts
    } catch { setMsg({ ok: false, text: "Could not hand the report to the preview tab (browser storage is full or blocked)." }); return; }
    if (!window.open("/backoffice/operations/report-preview", "_blank")) setMsg({ ok: false, text: "Pop-up blocked: allow pop-ups for this site, then click again." });
  };

  const push = () => report && customerId && run("push", async () => {
    const r = await call<{ emailed: boolean }>("/push", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ customer_id: customerId, report, send_email: email }) });
    setMsg({ ok: true, text: r.emailed ? "Saved to the client's CRM record and emailed." : "Saved to the client's CRM record." });
    loadHistory();
  });

  const redownload = (id: string, rDate: string) => run("redownload", async () => {
    const blob = await call<Blob>(`/${id}/pdf`, {}, true);
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `Portfolio Valuation Report - ${report?.client.name || customerName || "Client"} - ${rDate}.pdf`;
    a.click();
    URL.revokeObjectURL(a.href);
  });

  const mat = report?.matrices;
  const cmp = mat?.compare;
  const tf = mat?.timeframe;

  // ---- Explain text: every line is built from the values currently on screen ----
  const rows = report?.rows ?? [];
  const sumOf = (k: "invested" | "value") => {
    const v = rows.map((r) => inr(r[k]));
    return (v.length > 6 ? [...v.slice(0, 6), `… +${v.length - 6} more`] : v).join(" + ");
  };
  const perRow = (k: "invested" | "value") => rows.slice(0, 10).map((r, i) => `${i + 1}. ${r.name.slice(0, 40)} (${r.folio}): ₹${inr(r[k])}`).concat(rows.length > 10 ? [`… and ${rows.length - 10} more rows`] : []);
  const ratio = (a: number, b: number) => (b ? (a / b).toFixed(6) : "n/a");
  const nFlows = rows.reduce((s, r) => s + (r.flows?.length ?? 0), 0);
  const tfDays = (() => {
    const a = Date.parse(report?.client.inception ?? ""), b = Date.parse(report?.client.date ?? "");
    return isNaN(a) || isNaN(b) ? null : Math.round((b - a) / 864e5);
  })();
  const IDX_LBL: Record<string, string> = { n50: "Nifty 50", n500: "Nifty 500 TRI", mid150: "Nifty Midcap 150 TRI", small250: "Nifty Smallcap 250 TRI" };
  const exKpi: Record<string, string[]> = {
    "Invested amount": ["Source: column “Total invested (A+B)” of the holdings table below, read from the uploaded statement(s).", ...perRow("invested"), `Total = ${sumOf("invested")}`, `= ₹${inr(totals.invested)}`],
    "Current value": ["Source: column “Market value” of the holdings table (units × NAV on the statement date).", ...perRow("value"), `Total = ${sumOf("value")}`, `= ₹${inr(totals.value)}`],
    "Unrealised gain / (loss)": ["Gain = Current value − Invested amount", `= ₹${inr(totals.value)} − ₹${inr(totals.invested)}`, `= ₹${inr(totals.gain)}`],
    "Absolute return": ["Absolute return = (Current value ÷ Invested amount − 1) × 100", `= (${inr(totals.value)} ÷ ${inr(totals.invested)} − 1) × 100`, `= (${ratio(totals.value, totals.invested)} − 1) × 100`, `= ${inr(totals.abs)}%`, "Simple return: ignores when money went in. XIRR does not."],
    "Annualised return (XIRR)": [
      "XIRR = the rate r that solves: Σ cash flow ÷ (1 + r)^(days from first flow ÷ 365) = 0",
      `Outflows: ${nFlows} dated purchase(s) from the transaction-wise statement / CAS; inflow: ₹${inr(totals.value)} on ${report?.client.date || "valuation date"}.`,
      nFlows ? "Every purchase is discounted back to the first date; r is solved numerically until the sum is zero." : "No dated transactions were read, so each row uses an implied start date (flag † under 1 year, * estimated) and its own CAGR; PMS rows use the provider's IRR.",
      `Result: ${report?.xirr != null ? `${inr(report.xirr)}% p.a.` : "not computed"}`,
      "The field above is editable; “Recompute” re-solves it.",
    ],
    "Timeframe & Benchmark": [
      "Timeframe = Valuation date − Inception date (earliest dated purchase across all statements).",
      `= ${report?.client.date || "?"} − ${report?.client.inception || "?"}${tfDays != null ? ` = ${tfDays} days (${(tfDays / 365.25).toFixed(2)} years)` : ""}`,
      ...(cmp?.index_totals ? Object.entries(cmp.index_totals).map(([k, v]) => `${IDX_LBL[k] ?? k}: portfolio XIRR ${(cmp.portfolio_xirr ?? report?.xirr ?? 0).toFixed(2)}% vs index ${v.idx.toFixed(2)}% → ${(cmp.portfolio_xirr ?? report?.xirr ?? 0) > v.idx ? "beaten" : "not beaten"}`) : []),
      `Beat ${cmp?.indices_beaten ?? "—"} of 4 (portfolio XIRR above the index return on the same instalments).`,
    ],
  };
  const exWeight = (v: number, label: string) => [`Weight = ${label} market value ÷ Total market value × 100`, `= ${inr(v)} ÷ ${inr(totals.value)} × 100`, `= ${totals.value ? inr((v / totals.value) * 100) : "-"}%`];
  const exAbs = (v: number, i: number) => ["Absolute return = (Market value ÷ Total invested − 1) × 100", `= (${inr(v)} ÷ ${inr(i)} − 1) × 100`, `= (${ratio(v, i)} − 1) × 100`, `= ${i ? inr((v / i - 1) * 100) : "-"}%`, "Total invested is as read from the statement."];
  const exAlloc = (a: AllocItem, k: "gain" | "weight" | "abs_ret") => {
    const wd = a.gain - a.value + a.invested; // withdrawals are not sent separately; recovered from gain = value + withdrawals − invested
    if (k === "gain") return [`Gain = Current value + Withdrawals − Invested`, `= ${inr(a.value)} + ${inr(wd)} − ${inr(a.invested)}`, `= ₹${inr(a.gain)}`, "Withdrawals / dividend payouts are money already returned, so they count as gain.", `Group: ${a.count} holding(s) summed from the holdings table.`];
    if (k === "weight") return exWeight(a.value, a.name);
    return ["Absolute return = ((Value + Withdrawals) ÷ Invested − 1) × 100", `= ((${inr(a.value)} + ${inr(wd)}) ÷ ${inr(a.invested)} − 1) × 100`, `= (${ratio(a.value + wd, a.invested)} − 1) × 100`, `= ${a.invested ? inr(((a.value + wd) / a.invested - 1) * 100) : "-"}%`];
  };
  const exCmp = (who: string, ret: number, value: number | undefined, c: MatrixCell, k: string) => [
    `Your return (${who}) = ${ret.toFixed(2)}% (XIRR on the actual instalment dates)`,
    `Same instalments, same dates, put into ${IDX_LBL[k]}: each amount × (index level on valuation date ÷ index level on instalment date), then added up.`,
    `→ ${IDX_LBL[k]} value = ₹${inr(c.val ?? 0, 0)}${value != null ? ` (your value ₹${inr(value, 0)})` : ""}`,
    `${IDX_LBL[k]} return on those flows = ${c.idx.toFixed(2)}%`,
    `Lead = ${ret.toFixed(2)} − ${c.idx.toFixed(2)} = ${pctSigned(c.lead)} points`,
    value != null ? `₹ ahead = ${inr(value, 0)} − ${inr(c.val ?? 0, 0)} = ${rsSigned(value - (c.val ?? 0))}` : "",
    `Beaten? ${ret > c.idx ? "Yes" : "No"} (your return ${ret > c.idx ? "above" : "not above"} the index).`,
  ].filter(Boolean);
  const exRisk = (rm: RiskRow, col: string): string[] => {
    const src = `Fund: ${rm.name}${rm.nav_date ? ` · NAV as on ${rm.nav_date}` : ""}${rm.history_years != null ? ` · ${rm.history_years.toFixed(1)} yrs of history` : ""}`;
    switch (col) {
      case "value": { const m = rows.filter((x) => String(x.code ?? "") === rm.code); return ["Value = sum of this scheme's holdings (same AMFI code)", ...m.map((x) => `${x.folio}: ₹${inr(x.value)}`), `= ${m.map((x) => inr(x.value)).join(" + ")} = ₹${inr(rm.value)}`]; }
      case "cagr": return [src, "3Y CAGR = (NAV today ÷ NAV 3 years ago)^(1 ÷ 3) − 1", `Result: ${rm.cagr_3y?.toFixed(2) ?? "n/a"}%`, "NAV history: AMFI + mfapi.in."];
      case "up": return [src, "Up capture = fund's return in months the benchmark rose ÷ benchmark's return in those months × 100", `Result: ${rm.cap_up_3y?.toFixed(0) ?? "n/a"}%`, "Source: Advisorkhoj, 3-year window."];
      case "down": return [src, "Down capture = fund's return in months the benchmark fell ÷ benchmark's return in those months × 100", `Result: ${rm.cap_down_3y?.toFixed(0) ?? "n/a"}%`, "Lower is better. Source: Advisorkhoj, 3-year window."];
      case "ratio": return [src, "Capture ratio = Up capture ÷ Down capture", `= ${rm.cap_up_3y?.toFixed(0) ?? "n/a"} ÷ ${rm.cap_down_3y?.toFixed(0) ?? "n/a"}`, `= ${rm.cap_ratio_3y?.toFixed(2) ?? "n/a"}`, "Above 1.0 means the fund gains more in rallies than it loses in falls."];
      case "dd3": case "dda": return [src, `Max fall = lowest of (NAV_t − highest NAV so far) ÷ highest NAV so far, over ${col === "dd3" ? "the last 3 years" : "the fund's whole history"}`, `Result: ${(col === "dd3" ? rm.max_dd_3y : rm.max_dd_all)?.toFixed(1) ?? "n/a"}%`];
      default: return [src, "Fund Horizon score: category-relative scoring of returns, risk-adjusted ratios (capture ratio, Sortino, Sharpe over 1, 3 and 5 years; capture weighs most), drawdown and consistency.", `Score ${rm.fh_score?.toFixed(1) ?? "n/a"} → signal ${rm.fh_signal ?? rm.reason ?? "n/a"}${rm.recommended ? " · on the FH recommended list" : ""}`];
    }
  };
  const exStress = (st: { scenario: string; covered: string; change_inr: string; change_pct: string }, col: "inr" | "pct") => {
    const n = st.scenario.match(/fall(?:s)?(?: a further)? (\d+)%/)?.[1];
    return n
      ? [st.scenario, `Parametric: the stated fall is applied to every covered fund, nothing else moves.`, `Est. change = −(covered value × ${n} ÷ 100) = ${st.change_inr}`, `On covered = −${n}.0% by construction.`, `Covered = ${st.covered} of the mutual-fund value.`]
      : [st.scenario, `For each covered fund: fund value × its own fall in that window ÷ 100; then added up.`, `Est. change = Σ(value × own fall ÷ 100) = ${st.change_inr}`, `On covered = Est. change ÷ value of covered funds × 100 = ${st.change_pct}`, `Covered = ${st.covered} of the mutual-fund value (funds with history in that window).`, col === "inr" ? "Fund falls come from the NAV history of each scheme." : ""].filter(Boolean);
  };

  return (
    <div className="space-y-4">
      <div
        className={`${card} p-5`}
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          const dropped = Array.from(e.dataTransfer.files ?? []);
          if (dropped.length) upload(dropped, !!report?.rows.length);
        }}
      >
        <h2 className="text-lg font-bold">Client report — monthly portfolio valuation</h2>
        <p className="mt-1 text-[13.5px] text-[#667085] dark:text-[#9AA3B2]">
          Upload a statement. Fund Horizon turns it into one branded client report.
        </p>
        <div className="mt-3 grid gap-3 md:grid-cols-2">
          {[
            {
              title: "What you can upload",
              items: [
                "CAS from CAMS, KFintech, NSDL or CDSL",
                "FundsIndia folio-wise or transaction-wise valuation",
                "ProAffluence mutual fund summary or transaction report",
                "PMS statements and factsheets",
                "Direct equity holdings",
                "Excel, CSV, Word, or scanned images (read with OCR)",
              ],
            },
            {
              title: "What you get",
              items: [
                "Exact XIRR and investment timeframe",
                "Asset and category allocation",
                "Comparison with four Nifty indices",
                "Capture ratios, drawdowns and stress tests",
                "One consolidated Fund Horizon report",
              ],
            },
          ].map((col) => (
            <div
              key={col.title}
              className="rounded-xl border border-[#E4E9EF] dark:border-[#2A3340] bg-[#F8FAFC] dark:bg-[#161C26] p-4"
            >
              <h3 className="text-[11.5px] font-bold uppercase tracking-[0.08em] text-[#006F64] dark:text-[#75E1CE]">
                {col.title}
              </h3>
              <ul className="mt-2 space-y-1.5">
                {col.items.map((t) => (
                  <li key={t} className="flex gap-2 text-[13.5px] leading-snug text-[#344054] dark:text-[#C7CEDA]">
                    <span aria-hidden className="mt-[7px] h-1.5 w-1.5 shrink-0 rounded-full bg-[#006F64] dark:bg-[#75E1CE]" />
                    {t}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-2.5">
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border-[1.5px] border-dashed border-[#006F64] bg-[#F4FBF9] dark:bg-[#112220] px-3.5 py-2 text-[13.5px] font-bold text-[#006F64] dark:text-[#75E1CE] hover:bg-[#E6F4F1]">
            {busy === "parse" ? "Reading…" : "⬆ Upload statements & factsheets"}
            <input
              type="file"
              multiple
              accept=".pdf,.xlsx,.xlsm,.xls,.csv,.tsv,.docx,.html,.htm,.txt,application/pdf,image/png,image/jpeg,image/webp"
              className="hidden"
              disabled={busy !== null}
              onChange={(e) => {
                const picked = Array.from(e.target.files ?? []);
                e.target.value = "";
                if (picked.length) upload(picked, false);
              }}
            />
          </label>
          {report && report.rows.length > 0 && (
            <label className={`${btn} cursor-pointer`}>
              + Merge another statement
              <input
                type="file"
                multiple
                accept=".pdf,.xlsx,.xlsm,.xls,.csv,.tsv,.docx,.html,.htm,.txt,application/pdf,image/png,image/jpeg,image/webp"
                className="hidden"
                disabled={busy !== null}
                onChange={(e) => {
                  const picked = Array.from(e.target.files ?? []);
                  e.target.value = "";
                  if (picked.length) upload(picked, true);
                }}
              />
            </label>
          )}
          <div className="flex items-center gap-1.5">
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="PDF password (if encrypted CAS)"
              aria-label="PDF password (if encrypted CAS)"
              className={`${cell} w-52`}
            />
            {pendingFiles.length > 0 && (
              <button type="button" className={btnPrimary} disabled={busy !== null || !password.trim()} onClick={() => upload(pendingFiles, !!report?.rows.length)}>
                Unlock &amp; parse
              </button>
            )}
          </div>
          {report && (
            <button type="button" className={btn} disabled={busy !== null} onClick={recompute}>
              {busy === "analyze" ? "Computing…" : "↻ Recompute XIRR & matrices"}
            </button>
          )}
          <button type="button" className={btn} disabled={busy !== null} onClick={addBlankRow}>
            + Add row manually
          </button>
          {report && (
            <button type="button" className={btn} disabled={busy !== null} onClick={() => { setReport(null); setPendingDash(null); setWarnings([]); setFileResults([]); setMsg(null); }}>
              Clear
            </button>
          )}
        </div>

        {prog && <ProgressBar p={prog} />}

        {fileResults.length > 0 && (
          <div className="mt-2.5 flex flex-wrap gap-1.5">
            {fileResults.map((f, i) => (
              <span
                key={`${f.name}-${i}`}
                className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 text-[12px] ${
                  f.error ? "border-[#F5C451] bg-[#FFF8E6] text-[#9A6700] dark:border-[#8A6A1A] dark:bg-[#2A2210] dark:text-[#F5C451]" : "border-[#C9E8E2] bg-white text-[#172033] dark:border-[#24443F] dark:bg-[#171E2A] dark:text-[#EDF1F6]"
                }`}
              >
                <span className="font-semibold">{f.name}</span>
                <span className={hint}>
                  · {KIND_LABEL[f.kind] ?? f.kind}
                  {f.method === "ocr" ? " (OCR)" : ""}
                  {f.rows > 0 ? ` · ${f.rows} rows` : ""}
                  {f.flows > 0 ? ` · ${f.flows} txns` : ""}
                </span>
              </span>
            ))}
          </div>
        )}

        {warnings.map((w, i) => <p key={i} className="mt-2 text-[12.5px] text-[#9A6700] dark:text-[#F5C451]">{w}</p>)}
        {msg && <p role="status" className={`mt-2 text-[13px] ${msg.ok ? "text-[#147A3D] dark:text-[#6EE7A0]" : "text-[#B42318] dark:text-[#FF7D86]"}`}>{msg.text}</p>}
      </div>

      {report && (
        <div className={`${card} space-y-4 p-5`}>
          {/* Client, Dates, Timeframe & XIRR Metadata Bar */}
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-7">
            {([
              ["Client name", "name", "e.g. Aditya Parchure"],
              ["Report / Valuation date", "date", "e.g. 12 Nov 2026"],
              ["Inception / Start date", "inception", "e.g. 10 Jan 2019"],
              ["Investment timeframe", "timeframe", "e.g. 10 Jan 2019 to 12 Nov 2026"],
              ["ARN", "arn", "345439"],
              ["Phone", "phone", "Optional"],
            ] as const).map(([label, k, ph]) => (
              <label key={k} className="text-[12px] font-semibold">{label}
                <input
                  className={`${cell} mt-1`}
                  placeholder={ph}
                  value={report.client[k] ?? ""}
                  onChange={(e) => setReport({ ...report, client: { ...report.client, [k]: e.target.value } })}
                />
              </label>
            ))}
            <label className="text-[12px] font-semibold">Portfolio XIRR %
              <input
                className={`${cell} mt-1 font-bold text-[#006F64] dark:text-[#75E1CE]`}
                inputMode="decimal"
                placeholder="Auto"
                value={report.xirr ?? ""}
                onChange={(e) => setReport({ ...report, xirr: e.target.value === "" || isNaN(+e.target.value) ? null : +e.target.value })}
              />
            </label>
          </div>

          {/* Executive KPI Cards */}
          <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-6">
            {([
              ["Invested amount", `₹${inr(totals.invested)}`, `${report.rows.length} holding(s)`],
              ["Current value", `₹${inr(totals.value)}`, report.client.date ? `As on ${report.client.date}` : "Latest valuation"],
              ["Unrealised gain / (loss)", `₹${inr(totals.gain)}`, totals.gain >= 0 ? "Net appreciation" : "Net drawdown"],
              ["Absolute return", `${inr(totals.abs)}%`, "Total return on capital"],
              ["Annualised return (XIRR)", report.xirr != null ? `${inr(report.xirr)}% p.a.` : "—", cmp?.nifty500_xirr != null ? `vs Nifty 500 TRI ${cmp.nifty500_xirr.toFixed(2)}%` : "Money-weighted p.a."],
              ["Timeframe & Benchmark", report.client.timeframe || tf?.summary || (report.client.date ? `As on ${report.client.date}` : "—"), cmp?.indices_beaten != null ? `Beat ${cmp.indices_beaten} of 4 Nifty indices` : (tf?.live_nav_date ? `Live NAV ${tf.live_nav_date}` : "Consolidated view")],
            ] as const).map(([k, v, sub]) => (
              <div key={k} className="rounded-xl bg-[#E8EEFB] dark:bg-[#1B2740] px-3.5 py-2.5">
                <div className="text-[11px] uppercase tracking-wide text-[#5B6577] dark:text-[#9AA3B2]">{k}</div>
                <div className="mt-0.5 text-[15.5px] font-bold tabular-nums leading-snug"><Ex title={`${k}: how it is calculated`} lines={exKpi[k]}>{v}</Ex></div>
                <div className="mt-0.5 text-[11px] text-[#5B6577] dark:text-[#9AA3B2] truncate" title={sub}>{sub}</div>
              </div>
            ))}
          </div>

          {/* Consolidated Folio-Wise & Asset Holdings Table */}
          <div className="overflow-x-auto">
            <table className="w-full min-w-[1280px] border-collapse text-[12.5px]">
              <thead>
                <tr className="bg-[#0B2545] text-white">
                  {HEAD.map((h) => (
                    <th key={h} className="border border-[#2B3644] px-1.5 py-1.5 text-center font-semibold">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {report.rows.map((r, i) => {
                  const sig = r.fh_signal;
                  return (
                    <tr key={i} className="odd:bg-white even:bg-[#F8FAFB] dark:odd:bg-[#171E2A] dark:even:bg-[#1B2432]">
                      <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-1.5 text-right tabular-nums">{i + 1}</td>
                      <td className="border border-[#E4E9EF] dark:border-[#2B3644] p-0.5 min-w-[210px]">
                        <input className={cell} value={r.name} onChange={(e) => patchRow(i, { name: e.target.value })} />
                        {(r.category || r.asset_class || r.isin || r.code) && (
                          <div className={`${hint} px-1`}>
                            {[r.asset_class, r.category, r.code ? `AMFI ${r.code}` : "", r.isin || "", r.flag === "†" ? "† < 1 yr" : r.flag === "*" ? "* est. date" : ""].filter(Boolean).join(" · ")}
                          </div>
                        )}
                      </td>
                      <td className="border border-[#E4E9EF] dark:border-[#2B3644] p-0.5 w-28">
                        <input className={cell} value={r.folio} onChange={(e) => patchRow(i, { folio: e.target.value })} />
                      </td>
                      <td className="border border-[#E4E9EF] dark:border-[#2B3644] p-0.5 w-36">
                        <input
                          className={cell}
                          placeholder="e.g. Jan-20 – Oct-26"
                          value={r.period ?? ""}
                          onChange={(e) => patchRow(i, { period: e.target.value })}
                        />
                      </td>
                      {NUM_COLS.slice(0, 7).map((k) => (
                        <td key={k} className="border border-[#E4E9EF] dark:border-[#2B3644] p-0.5">
                          <input
                            className={`${cell} text-right`}
                            inputMode="decimal"
                            value={r[k]}
                            onChange={(e) => !isNaN(+e.target.value) && patchRow(i, { [k]: e.target.value === "" ? 0 : +e.target.value })}
                          />
                        </td>
                      ))}
                      <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-1.5 text-right tabular-nums">
                        <Ex title="Weight %" lines={exWeight(r.value, "this row's")}>{totals.value ? inr((r.value / totals.value) * 100) : "-"}</Ex>
                      </td>
                      <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-1.5 text-right tabular-nums">
                        <Ex title="Absolute return %" lines={exAbs(r.value, r.invested)}>{r.invested ? inr((r.value / r.invested - 1) * 100) : "-"}</Ex>
                      </td>
                      <td className="border border-[#E4E9EF] dark:border-[#2B3644] p-0.5 w-24">
                        <input
                          className={`${cell} text-right font-semibold`}
                          inputMode="decimal"
                          value={r.ann_ret}
                          onChange={(e) => !isNaN(+e.target.value) && patchRow(i, { ann_ret: e.target.value === "" ? 0 : +e.target.value })}
                        />
                      </td>
                      <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-1.5 py-1 text-[11px] tabular-nums">
                        {sig ? (
                          <span className={`inline-block rounded px-1.5 py-0.5 font-semibold ${SIG_BADGE[sig] ?? SIG_BADGE["Needs review"]}`}>
                            {sig}{r.fh_score != null ? ` · ${r.fh_score.toFixed(1)}` : ""}
                          </span>
                        ) : "—"}
                        {r.lead_n500_pct != null && (
                          <div className={`mt-0.5 font-semibold ${r.lead_n500_pct >= 0 ? "text-[#147A3D] dark:text-[#6EE7A0]" : "text-[#B42318] dark:text-[#FF7D86]"}`}>
                            {pctSigned(r.lead_n500_pct, 1)} vs N500
                          </div>
                        )}
                      </td>
                      <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-1.5 text-center">
                        <button
                          type="button"
                          aria-label={`Remove row ${i + 1}`}
                          disabled={report.rows.length <= 1}
                          className="text-[#B42318] dark:text-[#FF7D86] disabled:opacity-30"
                          onClick={() => setReport({ ...report, rows: report.rows.filter((_, j) => j !== i) })}
                        >
                          ✕
                        </button>
                      </td>
                    </tr>
                  );
                })}
                <tr className="bg-[#E8EEFB] dark:bg-[#1B2740] font-bold">
                  <td className="border border-[#C9D2E3] dark:border-[#2B3644] px-1.5" colSpan={3}>Grand Total</td>
                  <td className="border border-[#C9D2E3] dark:border-[#2B3644] px-1.5 text-center text-[11.5px]">{report.client.timeframe || tf?.summary || "-"}</td>
                  <td className="border border-[#C9D2E3] dark:border-[#2B3644] px-1.5 text-right tabular-nums"><Ex title="Grand total: Total invested" lines={exKpi["Invested amount"]}>{inr(totals.invested)}</Ex></td>
                  <td className="border border-[#C9D2E3] dark:border-[#2B3644] px-1.5 text-right tabular-nums">{inr(report.rows.reduce((s, r) => s + r.investments, 0))}</td>
                  <td className="border border-[#C9D2E3] dark:border-[#2B3644] px-1.5 text-right tabular-nums">{inr(report.rows.reduce((s, r) => s + r.div_reinv, 0))}</td>
                  <td className="border border-[#C9D2E3] dark:border-[#2B3644] px-1.5 text-right tabular-nums">{inr(report.rows.reduce((s, r) => s + r.div_payout, 0))}</td>
                  <td colSpan={2} className="border border-[#C9D2E3] dark:border-[#2B3644]" />
                  <td className="border border-[#C9D2E3] dark:border-[#2B3644] px-1.5 text-right tabular-nums"><Ex title="Grand total: Market value" lines={exKpi["Current value"]}>{inr(totals.value)}</Ex></td>
                  <td className="border border-[#C9D2E3] dark:border-[#2B3644] px-1.5 text-right">100.00</td>
                  <td className="border border-[#C9D2E3] dark:border-[#2B3644] px-1.5 text-right tabular-nums"><Ex title="Grand total: Absolute return %" lines={exKpi["Absolute return"]}>{inr(totals.abs)}</Ex></td>
                  <td className="border border-[#C9D2E3] dark:border-[#2B3644] px-1.5 text-right tabular-nums"><Ex title="Portfolio XIRR" lines={exKpi["Annualised return (XIRR)"]}>{report.xirr ?? "-"}</Ex></td>
                  <td colSpan={2} className="border border-[#C9D2E3] dark:border-[#2B3644]" />
                </tr>
              </tbody>
            </table>
          </div>

          {/* Investment Matrices Section */}
          {mat && (
            <details open className="rounded-xl border border-[#E4E9EF] dark:border-[#2B3644] bg-[#F8FAFB] dark:bg-[#1B2432] p-4">
              <summary className="cursor-pointer text-[14px] font-bold text-[#0B2545] dark:text-[#75E1CE]">
                Investment Matrices — Asset &amp; Category Allocation, 4-Index Nifty Benchmark Matrix, Capture Ratios, Drawdowns &amp; Stress Test
              </summary>
              <div className="mt-3.5 space-y-5">
                {/* 1. Asset & Category Allocation Matrices */}
                {((mat.asset_allocation && mat.asset_allocation.length > 0) || (mat.category_allocation && mat.category_allocation.length > 0)) && (
                  <div className="grid gap-4 lg:grid-cols-2">
                    {mat.asset_allocation && mat.asset_allocation.length > 0 && (
                      <div>
                        <h4 className="text-[12.5px] font-bold uppercase tracking-wider text-[#5B6577] dark:text-[#9AA3B2]">
                          Asset Class Allocation Matrix
                        </h4>
                        <div className="mt-1.5 overflow-x-auto">
                          <table className="w-full border-collapse bg-white dark:bg-[#171E2A] text-[12px] tabular-nums">
                            <thead>
                              <tr className="bg-[#0B2545] text-white">
                                {["Asset class", "Holdings", "Invested (₹)", "Current value (₹)", "Gain / Loss", "Weight %", "Abs. ret %"].map((h) => (
                                  <th key={h} className="border border-[#2B3644] px-2 py-1 text-left font-semibold">{h}</th>
                                ))}
                              </tr>
                            </thead>
                            <tbody>
                              {mat.asset_allocation.map((a) => (
                                <tr key={a.name}>
                                  <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 font-semibold">{a.name}</td>
                                  <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-center">{a.count}</td>
                                  <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-right">₹{inr(a.invested, 0)}</td>
                                  <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-right">₹{inr(a.value, 0)}</td>
                                  <td className={`border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-right font-semibold ${a.gain >= 0 ? "text-[#147A3D] dark:text-[#6EE7A0]" : "text-[#B42318] dark:text-[#FF7D86]"}`}>
                                    <Ex title="Asset class: Gain / Loss" lines={exAlloc(a, "gain")}>{rsSigned(a.gain)}</Ex>
                                  </td>
                                  <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-right"><Ex title="Asset class: Weight %" lines={exAlloc(a, "weight")}>{a.weight.toFixed(2)}%</Ex></td>
                                  <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-right"><Ex title="Asset class: Absolute return %" lines={exAlloc(a, "abs_ret")}>{a.abs_ret.toFixed(2)}%</Ex></td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    )}
                    {mat.category_allocation && mat.category_allocation.length > 0 && (
                      <div>
                        <h4 className="text-[12.5px] font-bold uppercase tracking-wider text-[#5B6577] dark:text-[#9AA3B2]">
                          Category Allocation Matrix
                        </h4>
                        <div className="mt-1.5 overflow-x-auto">
                          <table className="w-full border-collapse bg-white dark:bg-[#171E2A] text-[12px] tabular-nums">
                            <thead>
                              <tr className="bg-[#0B2545] text-white">
                                {["Category", "Holdings", "Invested (₹)", "Current value (₹)", "Gain / Loss", "Weight %", "Abs. ret %"].map((h) => (
                                  <th key={h} className="border border-[#2B3644] px-2 py-1 text-left font-semibold">{h}</th>
                                ))}
                              </tr>
                            </thead>
                            <tbody>
                              {mat.category_allocation.map((c) => (
                                <tr key={c.name}>
                                  <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 font-semibold">{c.name}</td>
                                  <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-center">{c.count}</td>
                                  <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-right">₹{inr(c.invested, 0)}</td>
                                  <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-right">₹{inr(c.value, 0)}</td>
                                  <td className={`border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-right font-semibold ${c.gain >= 0 ? "text-[#147A3D] dark:text-[#6EE7A0]" : "text-[#B42318] dark:text-[#FF7D86]"}`}>
                                    <Ex title="Category: Gain / Loss" lines={exAlloc(c, "gain")}>{rsSigned(c.gain)}</Ex>
                                  </td>
                                  <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-right"><Ex title="Category: Weight %" lines={exAlloc(c, "weight")}>{c.weight.toFixed(2)}%</Ex></td>
                                  <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-right"><Ex title="Category: Absolute return %" lines={exAlloc(c, "abs_ret")}>{c.abs_ret.toFixed(2)}%</Ex></td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {/* 2. 4-Index Nifty Benchmark Comparison Matrix */}
                {cmp?.matrix_rows && cmp.matrix_rows.length > 0 && (
                  <div>
                    <div className="flex flex-wrap items-baseline justify-between gap-2">
                      <h4 className="text-[13px] font-bold text-[#0B2545] dark:text-[#75E1CE]">
                        4-Index Nifty Benchmark Comparison Matrix — Portfolio beat {cmp.indices_beaten ?? 0} of 4 Nifty indices
                      </h4>
                      {cmp.primary_bench_label && (
                        <span className={hint}>
                          Primary benchmark: <b>{cmp.primary_bench_label}</b>
                          {cmp.primary_bench_ahead_inr != null ? ` (${rsSigned(cmp.primary_bench_ahead_inr)})` : ""}
                        </span>
                      )}
                    </div>
                    <div className="mt-1.5 overflow-x-auto">
                      <table className="w-full min-w-[780px] border-collapse bg-white dark:bg-[#171E2A] text-[12px] tabular-nums">
                        <thead>
                          <tr className="bg-[#0B2545] text-white">
                            <th className="border border-[#2B3644] px-2 py-1.5 text-left font-semibold">Fund</th>
                            <th className="border border-[#2B3644] px-2 py-1.5 text-center font-semibold">Period</th>
                            <th className="border border-[#2B3644] px-2 py-1.5 text-center font-semibold">Your return</th>
                            {([
                              ["n50", "Nifty 50"],
                              ["n500", "Nifty 500 TRI"],
                              ["mid150", "Nifty Midcap 150 TRI"],
                              ["small250", "Nifty Smallcap 250 TRI"],
                            ] as const).map(([k, lbl]) => (
                              <th key={k} className="border border-[#2B3644] px-2 py-1.5 text-center font-semibold">
                                {lbl}{cmp.primary_bench_key === k ? "*" : ""}
                              </th>
                            ))}
                            <th className="border border-[#2B3644] px-2 py-1.5 text-center font-semibold">Indices beaten</th>
                          </tr>
                        </thead>
                        <tbody>
                          {cmp.matrix_rows.map((mr, idx) => (
                            <tr key={idx}>
                              <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 font-semibold">
                                <div>{mr.name}</div>
                                {mr.bench_label && <div className={hint}>SEBI Benchmark: {mr.bench_label}</div>}
                              </td>
                              <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-center">{mr.period || "—"}</td>
                              <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-center font-bold"><Ex title="Your return" lines={[`Fund: ${mr.name}`, `Return = XIRR of this fund's own dated instalments, ending at today's value ₹${inr(mr.value ?? 0, 0)} on the valuation date.`, `Invested ₹${inr(mr.invested ?? 0, 0)} → value ₹${inr(mr.value ?? 0, 0)}`, `= ${mr.ret.toFixed(2)}% p.a.`, "Source: Transaction report / CAS dates; implied start date if no dated transactions (†/*)."]}>{mr.ret.toFixed(2)}%</Ex></td>
                              {(["n50", "n500", "mid150", "small250"] as const).map((k) => {
                                const c = mr.cells?.[k];
                                return (
                                  <td key={k} className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-center">
                                    {c ? (
                                      <>
                                        <Ex title={`${mr.name} vs ${IDX_LBL[k]}`} lines={exCmp("this fund", mr.ret, mr.value, c, k)}>
                                          <div className="text-[11px] text-[#667085] dark:text-[#9AA3B2]">{pctSigned(c.idx)}</div>
                                          <div className={`font-bold ${c.lead >= 0 ? "text-[#147A3D] dark:text-[#6EE7A0]" : "text-[#B42318] dark:text-[#FF7D86]"}`}>
                                            You {pctSigned(c.lead)}
                                          </div>
                                        </Ex>
                                      </>
                                    ) : "—"}
                                  </td>
                                );
                              })}
                              <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-center font-bold"><Ex title="Indices beaten" lines={(["n50", "n500", "mid150", "small250"] as const).map((k) => { const c = mr.cells?.[k]; return c ? `${IDX_LBL[k]}: ${mr.ret.toFixed(2)}% vs ${c.idx.toFixed(2)}% → ${mr.ret > c.idx ? "beaten" : "not beaten"}` : `${IDX_LBL[k]}: no data`; }).concat(`Count = ${mr.beaten} of 4`)}>{mr.beaten} of 4</Ex></td>
                            </tr>
                          ))}
                          {cmp.index_totals && (
                            <tr className="bg-[#E8EEFB] dark:bg-[#1B2740] font-bold">
                              <td className="border border-[#C9D2E3] dark:border-[#2B3644] px-2 py-1.5">Total portfolio (same instalments)</td>
                              <td className="border border-[#C9D2E3] dark:border-[#2B3644] px-2 py-1.5 text-center">{report.client.timeframe || tf?.summary || "—"}</td>
                              <td className="border border-[#C9D2E3] dark:border-[#2B3644] px-2 py-1.5 text-center">{(cmp.portfolio_xirr ?? report.xirr ?? 0).toFixed(2)}%</td>
                              {(["n50", "n500", "mid150", "small250"] as const).map((k) => {
                                const tc = cmp.index_totals?.[k];
                                return (
                                  <td key={k} className="border border-[#C9D2E3] dark:border-[#2B3644] px-2 py-1 text-center">
                                    {tc ? (
                                      <>
                                        <Ex title={`Total portfolio vs ${IDX_LBL[k]}`} lines={exCmp("whole portfolio, all instalments", cmp.portfolio_xirr ?? report.xirr ?? 0, cmp.total_value ?? totals.value, tc, k)}>
                                          <div className="text-[11px] font-normal text-[#667085] dark:text-[#9AA3B2]">{pctSigned(tc.idx)}</div>
                                          <div className={tc.lead >= 0 ? "text-[#147A3D] dark:text-[#6EE7A0]" : "text-[#B42318] dark:text-[#FF7D86]"}>
                                            You {pctSigned(tc.lead)}
                                          </div>
                                        </Ex>
                                      </>
                                    ) : "—"}
                                  </td>
                                );
                              })}
                              <td className="border border-[#C9D2E3] dark:border-[#2B3644] px-2 py-1.5 text-center"><Ex title="Indices beaten" lines={exKpi["Timeframe & Benchmark"].slice(2)}>{cmp.indices_beaten ?? 0} of 4</Ex></td>
                            </tr>
                          )}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {/* 3. Fund Horizon Quality, Risk, Capture Ratios & Drawdown Matrix */}
                {mat.risk_matrix && mat.risk_matrix.length > 0 && (
                  <div>
                    <h4 className="text-[12.5px] font-bold uppercase tracking-wider text-[#5B6577] dark:text-[#9AA3B2]">
                      Fund Horizon Quality, Capture Ratios &amp; Drawdown Matrix
                    </h4>
                    <div className="mt-1.5 overflow-x-auto">
                      <table className="w-full min-w-[780px] border-collapse bg-white dark:bg-[#171E2A] text-[12px] tabular-nums">
                        <thead>
                          <tr className="bg-[#0B2545] text-white">
                            {["Scheme", "Category", "Value (₹)", "3Y CAGR", "Up Capture", "Down Capture", "Capture Ratio", "Max Fall (3Y)", "Max Fall (All)", "FH Score", "FH Signal", "NAV Date"].map((h) => (
                              <th key={h} className="border border-[#2B3644] px-2 py-1 text-left font-semibold">{h}</th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {mat.risk_matrix.map((rm) => {
                            const sig = rm.fh_signal || (rm.reason ? "Excluded" : "—");
                            return (
                              <tr key={rm.code}>
                                <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 font-semibold">
                                  {rm.name}{rm.recommended ? " ★" : ""}
                                </td>
                                <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1">{rm.category || "—"}</td>
                                <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-right"><Ex title="Value" lines={exRisk(rm, "value")}>₹{inr(rm.value, 0)}</Ex></td>
                                <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-right"><Ex title="3Y CAGR" lines={exRisk(rm, "cagr")}>{rm.cagr_3y != null ? `${rm.cagr_3y.toFixed(2)}%` : "—"}</Ex></td>
                                <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-center"><Ex title="Up capture" lines={exRisk(rm, "up")}>{rm.cap_up_3y != null ? `${rm.cap_up_3y.toFixed(0)}%` : "—"}</Ex></td>
                                <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-center"><Ex title="Down capture" lines={exRisk(rm, "down")}>{rm.cap_down_3y != null ? `${rm.cap_down_3y.toFixed(0)}%` : "—"}</Ex></td>
                                <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-center font-bold"><Ex title="Capture ratio" lines={exRisk(rm, "ratio")}>{rm.cap_ratio_3y != null ? rm.cap_ratio_3y.toFixed(2) : "—"}</Ex></td>
                                <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-right text-[#B42318] dark:text-[#FF7D86]"><Ex title="Max fall (3Y)" lines={exRisk(rm, "dd3")}>{rm.max_dd_3y != null ? `${rm.max_dd_3y.toFixed(1)}%` : "—"}</Ex></td>
                                <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-right text-[#B42318] dark:text-[#FF7D86]"><Ex title="Max fall (all)" lines={exRisk(rm, "dda")}>{rm.max_dd_all != null ? `${rm.max_dd_all.toFixed(1)}%` : "—"}</Ex></td>
                                <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-center font-bold"><Ex title="FH score" lines={exRisk(rm, "score")}>{rm.fh_score != null ? rm.fh_score.toFixed(1) : "—"}</Ex></td>
                                <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-center">
                                  <span className={`rounded px-1.5 py-0.5 text-[11px] font-semibold ${SIG_BADGE[sig] ?? SIG_BADGE["Needs review"]}`}>{sig}</span>
                                </td>
                                <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-center">{rm.nav_date || "—"}</td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {/* 4. Stress Test & Observations */}
                {((mat.stress_test && mat.stress_test.length > 0) || (mat.recommendations && mat.recommendations.length > 0)) && (
                  <div className="grid gap-4 md:grid-cols-2">
                    {mat.stress_test && mat.stress_test.length > 0 && (
                      <div>
                        <h4 className="text-[12.5px] font-bold uppercase tracking-wider text-[#5B6577] dark:text-[#9AA3B2]">
                          Stress Test Matrix: What if markets fall again?
                        </h4>
                        <div className="mt-1.5 overflow-x-auto">
                          <table className="w-full border-collapse bg-white dark:bg-[#171E2A] text-[12px] tabular-nums">
                            <thead>
                              <tr className="bg-[#0B2545] text-white">
                                {["Scenario", "Covered", "Est. change", "On covered"].map((h) => (
                                  <th key={h} className="border border-[#2B3644] px-2 py-1 text-left font-semibold">{h}</th>
                                ))}
                              </tr>
                            </thead>
                            <tbody>
                              {mat.stress_test.map((st, i) => (
                                <tr key={i}>
                                  <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1">{st.scenario}</td>
                                  <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-center">{st.covered}</td>
                                  <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-right font-semibold text-[#B42318] dark:text-[#FF7D86]"><Ex title="Est. change" lines={exStress(st, "inr")}>{st.change_inr}</Ex></td>
                                  <td className="border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1 text-right font-semibold text-[#B42318] dark:text-[#FF7D86]"><Ex title="On covered" lines={exStress(st, "pct")}>{st.change_pct}</Ex></td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    )}
                    {mat.recommendations && mat.recommendations.length > 0 && (
                      <div>
                        <h4 className="text-[12.5px] font-bold uppercase tracking-wider text-[#5B6577] dark:text-[#9AA3B2]">
                          Portfolio Observations &amp; Actionable Flags
                        </h4>
                        <ul className="mt-1.5 space-y-1.5 text-[12.5px]">
                          {mat.recommendations.map((rec, i) => (
                            <li key={i} className="rounded-lg border border-[#E4E9EF] dark:border-[#2B3644] bg-white dark:bg-[#171E2A] px-3 py-2">
                              <div className="font-bold text-[#0B2545] dark:text-[#75E1CE]">{rec.title}</div>
                              <div className="mt-0.5 text-[#475467] dark:text-[#9AA3B2]">{rec.body}</div>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </details>
          )}

          {report.factsheets.map((f, fi) => (
            <div key={fi}>
              <h3 className="text-[13.5px] font-bold">Factsheet highlights — {f.source}</h3>
              <div className="mt-1 grid gap-1.5 sm:grid-cols-2">
                {f.items.map((it, ii) => (
                  <div key={ii} className="flex items-center gap-2">
                    <span className="w-40 shrink-0 text-[12.5px]">{it.label}</span>
                    <input
                      className={cell}
                      value={it.value}
                      onChange={(e) => setReport({
                        ...report,
                        factsheets: report.factsheets.map((x, a) => (a === fi ? { ...x, items: x.items.map((y, b) => (b === ii ? { ...y, value: e.target.value } : y)) } : x)),
                      })}
                    />
                  </div>
                ))}
              </div>
            </div>
          ))}

          <div className="flex flex-wrap items-center gap-3 border-t border-[#E4E9EF] dark:border-[#2B3644] pt-3">
            <button type="button" className={btn} onClick={download} disabled={busy !== null}>
              ⬇ Download Consolidated PDF
            </button>
            <button type="button" className={btnPrimary} onClick={push} disabled={busy !== null || !customerId} title={customerId ? undefined : "Select a client above first"}>
              {busy === "push" ? "Pushing…" : `Push to ${customerName ?? "client"} CRM`}
            </button>
            <label className="inline-flex items-center gap-1.5 text-[13px]">
              <input type="checkbox" checked={report?.attach_statements ?? true} onChange={(e) => report && setReport({ ...report, attach_statements: e.target.checked })} /> Attach the uploaded statements to the PDF
            </label>
            <label className="inline-flex items-center gap-1.5 text-[13px]">
              <input type="checkbox" checked={email} onChange={(e) => setEmail(e.target.checked)} /> Also email the PDF to the client
            </label>
            {!customerId && <span className="text-[12.5px] text-[#9A6700] dark:text-[#F5C451]">Select a Client / Household above to push &amp; email.</span>}
          </div>

          {customerId && history.length > 0 && (
            <div className="border-t border-[#E4E9EF] dark:border-[#2B3644] pt-3">
              <h3 className="text-[13px] font-bold">Saved client reports for this client</h3>
              <div className="mt-1.5 flex flex-wrap gap-2">
                {history.map((h) => (
                  <button key={h.id} type="button" className={btn} disabled={busy !== null} onClick={() => redownload(h.id, h.report_date)}>
                    ⬇ {h.report_date || "Report"}{h.emailed_at ? " · emailed" : ""}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

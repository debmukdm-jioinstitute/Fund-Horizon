"use client";

import React, { useState } from "react";
import { Ex, PREVIEW_KEY, call } from "./ClientReport";
import ClassificationConfirm, { type ConfirmedRule, type UnmatchedScheme } from "./ClassificationConfirm";
import XirrReview from "./XirrReview";

interface Glance { portfolio: string; net: number | null; value: number | null; gain: number | null; xirr: number | null }
interface FyRow { fy: string; value: number | null; new: number | null; out: number | null; xirr: number | null; abs?: boolean }
type Pms = Record<string, string | number | null>;
interface Member { member: string; net: number; value: number; gain: number; ret: number | null; abs?: boolean }
interface Check { check: string; statement: number | null; ours: number | null; diff: number | null }
interface Wb {
  title: string; group_head: string; family: string; category: string; inception: string; report_date: string;
  glance: Glance[]; fy: FyRow[]; since_xirr: number | null; alloc: Record<string, { debt: number; equity: number; hybrid: number; pms: number }>;
  members: Member[]; pms: Pms[]; notes: string[]; checks: Check[];
}
interface Report {
  audit_id?: string | null;
  rows: { name: string; value: number; invested: number; div_payout: number; asset_class?: string }[];
  source_files?: { id: string; name: string; size: number }[]; wb: Wb | null; xirr?: number | null; client?: { name: string; date: string };
  warnings?: string[];
  // Schemes the classifier could not place. When present the run is stopped
  // and the confirm screen is shown instead of the report summary. The parse
  // endpoint fills this; entries may be bare names or { name, suggestion }.
  unmatched?: (UnmatchedScheme | string)[] | null;
  belonging?: { ok: boolean; investors: { investor: string; files: string[] }[]; duplicates: { folio: string; scheme: string; files: string[]; blocking: boolean }[]; unknown_investor_files: string[] };
}

// Per-source upload slots (methodology steps 1 and 2). Each file is posted with
// its slot id so the server knows which source it came from.
export type XirrUploadSlot = "fundsindia-ledger" | "proaffluence-ledger" | "prudent-valuation" | "fundsindia-valuation" | "pms-factsheet";
interface SlotDef { id: XirrUploadSlot; badge: string; title: string; hint: string; needed: string; required: boolean; tone: "indigo" | "green"; primary?: boolean; wide?: boolean }
const SLOTS: SlotDef[] = [
  { id: "fundsindia-ledger", badge: "Required", title: "FundsIndia transaction statement", hint: "Full transaction statement, all investors, from first date. Every cash flow, plus current NAV and value per holding.", needed: "the FundsIndia full transaction statement, all investors, from first date", required: true, tone: "indigo", primary: true },
  { id: "proaffluence-ledger", badge: "Required for money held there", title: "ProAffluence All Transactions", hint: "Same purpose as the FundsIndia statement, for money held on ProAffluence.", needed: "the ProAffluence All Transactions statement, if any money is held there", required: true, tone: "indigo" },
  { id: "prudent-valuation", badge: "Required for money held there", title: "Prudent Client Wise Valuation", hint: "The only Prudent input. Calculated on units currently held; redemptions are not included.", needed: "the Prudent Client Wise Valuation report, if any money is held there", required: true, tone: "indigo" },
  { id: "fundsindia-valuation", badge: "Optional", title: "FundsIndia valuation report", hint: "Cross-check only. Lists units still held.", needed: "the FundsIndia valuation report (optional, cross-check only)", required: false, tone: "green" },
  { id: "pms-factsheet", badge: "Required for PMS", title: "PMS factsheets", hint: "One factsheet per PMS account (WealthSpectrum format): contribution, withdrawal, value, returns.", needed: "one PMS factsheet per PMS account, if any PMS money is held", required: true, tone: "indigo", wide: true },
];
const MAX_FILES = 20;
const MAX_BYTES = 15 * 1024 * 1024;

// XIRR screens (commits 4 and 7), wired into this component. An unmatched scheme
// stops the run: the parse response carries `unmatched` and the confirm screen
// is shown instead of the report summary, with Preview / Save out of reach
// until the names are confirmed and the run is rebuilt. The review screen
// renders below the summary whenever the run has an audit_id.
export interface XirrScreenHooks {
  onUnknownSchemes?: (names: string[]) => void;
  onReviewReady?: (report: Report) => void;
}

const inr = (v: number | null | undefined, d = 0) => (v == null ? "–" : v.toLocaleString("en-IN", { minimumFractionDigits: d, maximumFractionDigits: d }));
const pct = (v: number | null | undefined, d = 2) => (v == null ? "–" : `${(v * 100).toFixed(d)}%`);
const card = " border border-terminal-border  bg-terminal-surface ";
const th = "px-2.5 py-1.5 text-right text-[11.5px] font-bold uppercase tracking-wide text-terminal-secondary ";
const td = "px-2.5 py-1.5 text-right tabular-nums text-[13px]";
const hl = "bg-[#FDF1E7] font-bold dark:bg-[#2A2118]";
const line = "border-b border-[#EEF1F5] dark:border-[#242E3D]";
const btnPrimary = "inline-flex items-center gap-1.5  bg-terminal-accent px-3 py-1.5 text-[12.5px] font-semibold text-terminal-bg hover:opacity-90 disabled:opacity-40";
const btn = "inline-flex items-center gap-1.5  border border-terminal-border  bg-terminal-surface  px-3 py-1.5 text-[12.5px] font-semibold hover:border-terminal-accent disabled:opacity-40";
const H = ({ children }: { children: React.ReactNode }) => <h3 className="mb-2 mt-5 text-[12px] font-bold uppercase tracking-[0.08em] text-terminal-accent ">{children}</h3>;
const Table = ({ head, children }: { head: string[]; children: React.ReactNode }) => (
  <div className="overflow-x-auto">
    <table className="w-full min-w-[560px]">
      <thead><tr className="border-b border-terminal-border ">{head.map((h, i) => <th key={h} className={`${th} ${i === 0 ? "!text-left" : ""}`}>{h}</th>)}</tr></thead>
      <tbody>{children}</tbody>
    </table>
  </div>
);

const icon = (d: string) => function Icon({ className }: { className?: string }) {
  return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className}><path d={d} /></svg>;
};
const IconBook = icon("M4 5.5 11 4v16l-7 1.5zM13 4l7 1.5v16L13 20z");
const IconFile = icon("M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8zM14 3v5h5M9 13h6M9 17h6");
const IconFiles = icon("M9 7h8a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2V9a2 2 0 0 1 2-2zM5 15V5a2 2 0 0 1 2-2h8");
const IconUp = icon("M12 16V4M7 9l5-5 5 5M5 20h14");

// Upload card: any file type, by click or by dropping files on it.
// `hint` says what the slot is for. `needed` names exactly what is missing when
// the slot is empty, shown as N/A (never guessed).
function DropCard({ tone, icon: ic, badge, title, hint, needed, required, files, onFiles, button, primary }: { tone: "indigo" | "green"; icon: React.ReactNode; badge: string; title: string; hint?: string; needed?: string; required?: boolean; files: File[]; onFiles: (f: File[]) => void; button: string; primary?: boolean }) {
  const t = tone === "indigo" ? "border-[#DAD7F2] bg-[#F1EFFD] dark:border-[#2E3158] " : "border-[#D9E6DF] bg-[#EEF4F0] dark:border-[#24382F] dark:bg-[#17241E]";
  return (
    <div className={` border p-5 ${t}`} onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); onFiles(Array.from(e.dataTransfer.files)); }}>
      <div className="flex items-start justify-between gap-3">
        <span className="flex h-10 w-10 items-center justify-center  bg-terminal-surface text-[#2B2F52] dark:bg-[#161826] dark:text-white" aria-hidden>{ic}</span>
        <span className="text-[12.5px] text-[#4B4F6E] dark:text-[#B8BBDD]">{badge}</span>
      </div>
      <h3 className="mt-5 text-[16px] font-semibold text-[#1F2340] dark:text-white">{title}</h3>
      {hint && <p className="mt-1 text-[13px] leading-snug text-[#4B4F6E] dark:text-[#B8BBDD]">{hint}</p>}
      <label className={`mt-4 inline-flex cursor-pointer items-center gap-2  px-5 py-3 text-[14.5px] font-semibold ${primary ? "bg-terminal-accent text-terminal-bg hover:bg-[#4338CA]" : "border border-[#D5D8DD] bg-terminal-surface text-[#1F2340] hover:border-terminal-accent dark:border-[#2E3158] dark:bg-[#161826] dark:text-white"}`}>
        <IconUp className="h-4 w-4" />{button}
        <input type="file" multiple className="hidden" onChange={(e) => { onFiles(Array.from(e.target.files ?? [])); e.target.value = ""; }} />
      </label>
      {!!files.length && <p className="mt-3 break-words text-[12.5px] text-[#4B4F6E] dark:text-[#B8BBDD]">✔ {files.map((f) => f.name).join(", ")}</p>}
      {!files.length && needed && (
        <p className={`mt-3 text-[12.5px] ${required ? "font-semibold text-[#B42318] dark:text-[#FF7D86]" : "text-[#4B4F6E] dark:text-[#B8BBDD]"}`}>
          N/A — needed: {needed}.
        </p>
      )}
    </div>
  );
}

export default function ClientReport2({ customerId, xirrHooks }: { customerId?: string; xirrHooks?: XirrScreenHooks }) {
  const [report, setReport] = useState<Report | null>(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [slotFiles, setSlotFiles] = useState<Record<XirrUploadSlot, File[]>>({
    "fundsindia-ledger": [], "proaffluence-ledger": [], "prudent-valuation": [], "fundsindia-valuation": [], "pms-factsheet": [],
  });
  const [password, setPassword] = useState("");
  const [confirmBusy, setConfirmBusy] = useState(false);

  const allFiles = SLOTS.flatMap((s) => slotFiles[s.id].map((f) => ({ slot: s.id, file: f })));
  const setSlot = (id: XirrUploadSlot, incoming: File[]) => {
    const kept = incoming.filter((f) => f.size <= MAX_BYTES);
    if (kept.length < incoming.length) setMsg({ ok: false, text: "A file larger than 15 MB was left out." });
    const room = MAX_FILES - (allFiles.length - slotFiles[id].length);
    const add = kept.slice(0, Math.max(0, room));
    if (add.length < kept.length) setMsg({ ok: false, text: `Only ${MAX_FILES} files can be uploaded at once.` });
    else if (kept.length === incoming.length) setMsg(null);
    setSlotFiles((prev) => ({ ...prev, [id]: [...prev[id], ...add] }));
  };

  const build = async () => {
    if (!allFiles.length) return;
    setBusy(true); setMsg(null);
    try {
      const fd = new FormData();
      allFiles.forEach(({ slot, file }) => { fd.append("files", file); fd.append("slot", slot); });
      if (password.trim()) fd.append("password", password.trim());
      const d = await call<Report>("/v2/parse", { method: "POST", body: fd });
      // Normalise `unmatched` to the confirm screen's shape: the endpoint may
      // send bare names or { name, suggestion } objects.
      const unmatched = (d.unmatched ?? []).map((u) => (typeof u === "string" ? { name: u } : u));
      const parsed = { ...d, unmatched };
      setReport(parsed);
      // Commit 4: an unmatched scheme stops the run. The confirm screen below
      // is shown and the summary stays hidden until the names are confirmed.
      if (unmatched.length) xirrHooks?.onUnknownSchemes?.(unmatched.map((u) => u.name));
      // Commit 7: the review screen renders from this report's audit_id.
      xirrHooks?.onReviewReady?.(parsed);
      setMsg({ ok: true, text: `${d.rows.length} holdings read${d.wb ? " from the workbook." : "."}` });
    } catch (e) { setMsg({ ok: false, text: e instanceof Error ? e.message : "Something went wrong." }); } finally { setBusy(false); }
  };

  // Commit 4: save the staff-confirmed classifications as exact-name rules,
  // then resume the run from the same uploaded files.
  const confirmSchemes = async (rules: ConfirmedRule[]) => {
    setConfirmBusy(true);
    try {
      await call("/v2/classify/confirm", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rules }),
      });
      await build();
    } catch (e) {
      setMsg({ ok: false, text: e instanceof Error ? e.message : "Could not save the classifications." });
    } finally {
      setConfirmBusy(false);
    }
  };

  // The 1.0 payload without the workbook view; the preview tab has the section ticks, hover details and the PDF download.
  // `unmatched` is run state, not report data, so it is left out as well.
  const payload = () => { const { wb, unmatched: _unmatched, ...r } = report!; void wb; void _unmatched; return r; };

  const preview = () => {
    try { localStorage.setItem(PREVIEW_KEY, JSON.stringify(payload())); } catch { setMsg({ ok: false, text: "Browser storage full or blocked." }); return; }
    if (!window.open("/backoffice/operations/report-preview", "_blank")) setMsg({ ok: false, text: "Pop-up blocked. Allow pop-ups and retry." });
  };

  const push = async (sendEmail: boolean) => {
    if (!report || !customerId) return;
    setBusy(true);
    try {
      const d = await call<{ emailed: boolean }>("/push", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ customer_id: customerId, report: payload(), send_email: sendEmail }) });
      setMsg({ ok: true, text: sendEmail ? (d.emailed ? "Saved to CRM and emailed to the client." : "Saved to CRM. Email was not sent.") : "Saved to CRM." });
    } catch (e) { setMsg({ ok: false, text: e instanceof Error ? e.message : "Could not save." }); } finally { setBusy(false); }
  };

  const wb = report?.wb;
  // Normalised here as well as in build(): the parse response may send bare
  // names, and the confirm screen takes { name, suggestion } objects.
  const unmatched: UnmatchedScheme[] = (report?.unmatched ?? []).map((u) => (typeof u === "string" ? { name: u } : u));
  const stopped = unmatched.length > 0;
  const rows = report?.rows ?? [];
  const exGlance = (g: Glance, k: "net" | "value" | "gain"): string[] => {
    const src = rows.filter((r) => g.portfolio === "Total" || (g.portfolio === "PMS") === (r.asset_class === "PMS"));
    const buy = src.reduce((s, r) => s + r.invested, 0), out = src.reduce((s, r) => s + r.div_payout, 0), val = src.reduce((s, r) => s + r.value, 0);
    if (k === "net") return ["Net investment = purchases and switch-ins − redemptions, switch-outs and dividends paid out", `= ₹${inr(buy)} − ₹${inr(out)}`, `= ₹${inr(g.net)}`, `Source: Holdings sheet, ${src.length} lines.`];
    if (k === "value") return ["Current value = units held × AMFI NAV on the report date (PMS: portfolio value as printed by the manager)", `Sum of ${src.length} lines = ₹${inr(val)}`];
    return ["Gain = Current value − Net investment (realised and unrealised)", `= ₹${inr(g.value)} − ₹${inr(g.net)}`, `= ₹${inr(g.gain)}`];
  };
  const exFy = (y: FyRow): string[] => [
    `${y.fy}: value on 31 March = units held that day × AMFI NAV that day (Year End sheet).`,
    `New investments ₹${inr(y.new)} − redemptions and payouts ₹${inr(y.out)} = net ₹${inr((y.new ?? 0) - (y.out ?? 0))}`,
    y.xirr == null ? "XIRR not available." : `XIRR ${pct(y.xirr)}: the rate r that solves Σ dated flow ÷ (1 + r)^(days ÷ 365) = 0 over this year's flows.`,
  ];

  return (
    <div className="space-y-4  bg-[#F5F4FE] p-3 dark:bg-[#161826] sm:p-6">
      <section className=" bg-terminal-accentBg p-5  sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-3">
            <span className="flex h-14 w-14 shrink-0 items-center justify-center  bg-terminal-accent text-terminal-bg" aria-hidden><IconBook className="h-7 w-7" /></span>
            <h2 className="text-[28px] font-semibold leading-none text-[#1F2340] dark:text-white sm:text-[34px]">Client report <span className="ml-1  bg-terminal-surface px-3 py-1 text-terminal-accent dark:bg-[#161826] ">2.0</span></h2>
          </div>
          <span className=" bg-terminal-accent px-3 py-1.5 text-[12px] font-semibold uppercase tracking-wide text-terminal-bg">New version</span>
        </div>
        <p className="mt-3 text-[15px] text-terminal-accent ">Summary Report workbook</p>
        <p className="mt-3 max-w-4xl text-[14.5px] leading-relaxed text-[#2B2F52] dark:text-[#D5D7F0]">
          Upload each statement into its own slot. A Summary Report workbook is also accepted and its figures are used unchanged.
        </p>
      </section>

      <section className=" border border-[#E4E2F5] bg-terminal-surface p-4 dark:border-[#2E3158] dark:bg-[#1B1E36] sm:p-6">
        <div className="grid gap-4 md:grid-cols-2">
          {SLOTS.map((s) => (
            <div key={s.id} className={s.wide ? "md:col-span-2" : ""}>
              <DropCard tone={s.tone} icon={s.id === "pms-factsheet" ? <IconFiles className="h-5 w-5" /> : <IconFile className="h-5 w-5" />} badge={s.badge} title={s.title} hint={s.hint} needed={s.needed} required={s.required} files={slotFiles[s.id]} onFiles={(f) => setSlot(s.id, f)} button="Choose files" primary={s.primary} />
            </div>
          ))}
        </div>
        <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-[#ECEAF8] pt-4 dark:border-[#2E3158]">
          <p role="status" className={`text-[13px] ${msg ? (msg.ok ? "text-[#147A3D] dark:text-[#6EE7A0]" : "text-[#B42318] dark:text-[#FF7D86]") : "text-[#4B4F6E] dark:text-[#B8BBDD]"}`}>
            {msg ? msg.text : allFiles.length ? `${allFiles.length} file(s) ready.` : "Upload a file to build."}
          </p>
          <div className="flex flex-wrap items-center gap-2.5">
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="PDF password (if any)" aria-label="PDF password" className="w-44  border border-[#DAD7F2] bg-terminal-surface px-2.5 py-2 text-[13px] dark:border-[#2E3158] dark:bg-[#161826]" />
            <button className=" bg-terminal-accent px-5 py-2.5 text-[14.5px] font-semibold text-terminal-bg hover:bg-[#4338CA] disabled:bg-[#ECEAF8] disabled:text-[#8A8DA8] dark:disabled:bg-[#2E3158]" disabled={!allFiles.length || busy} onClick={build}>{busy ? "Working…" : "Build report"}</button>
          </div>
        </div>
      </section>

      {stopped && (
        <ClassificationConfirm
          key={unmatched.map((u) => u.name).join("|")}
          unmatched={unmatched}
          onConfirm={confirmSchemes}
          busy={confirmBusy || busy}
        />
      )}

      {report && !wb && !stopped && (
        <div className={`${card} p-5`}>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold">{report.client?.name || "Client"} · {report.client?.date}</h2>
              <p className="text-[13px] text-terminal-secondary ">{report.rows.length} holding(s) · total value ₹{inr(report.rows.reduce((s, r) => s + r.value, 0))}{report.xirr != null ? ` · XIRR ${report.xirr.toFixed(2)}%` : ""}</p>
            </div>
            <div className="flex gap-2">
              <button className={btnPrimary} onClick={preview}>Preview &amp; download PDF</button>
              <button className={btn} disabled={!customerId || busy} onClick={() => push(false)} title={customerId ? "" : "Pick a client"}>Save to CRM</button>
              <button className={btnPrimary} disabled={!customerId || busy} onClick={() => push(true)} title={customerId ? "" : "Pick a client"}>Save and email to client</button>
            </div>
          </div>
          {(report.warnings ?? []).slice(0, 8).map((w) => <p key={w} className="mt-2 text-[12.5px] text-[#9A6700]">{w}</p>)}
        </div>
      )}

      {wb && report && !stopped && (
        <div className={`${card} p-5`}>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold">{wb.title}</h2>
              <p className="text-[12.5px] text-terminal-secondary ">Fund Horizon | AMFI Registered Mutual Fund Distributor | ARN-345439</p>
            </div>
            <div className="flex gap-2">
              <button className={btnPrimary} onClick={preview}>Preview &amp; download PDF</button>
              <button className={btn} disabled={!customerId || busy} onClick={() => push(false)} title={customerId ? "" : "Pick a client"}>Save to CRM</button>
              <button className={btnPrimary} disabled={!customerId || busy} onClick={() => push(true)} title={customerId ? "" : "Pick a client"}>Save and email to client</button>
            </div>
          </div>
          <dl className="mt-3 grid gap-x-6 gap-y-1 text-[13px] sm:grid-cols-[auto_1fr]">
            {([["Group head name", wb.group_head], ["Family members", wb.family], ["Category", wb.category], ["Inception date", wb.inception], ["Report date", wb.report_date]] as [string, string][]).map(([k, v]) => (
              <React.Fragment key={k}><dt className="font-bold">{k}</dt><dd>{v}</dd></React.Fragment>
            ))}
          </dl>

          <H>Portfolio at a glance</H>
          <Table head={["Portfolio", "Net investment (Rs)", "Current value (Rs)", "Gain (Rs)", "XIRR"]}>
            {wb.glance.map((g) => (
              <tr key={g.portfolio} className={`${line} ${g.portfolio === "Total" ? hl : ""}`}>
                <td className={`${td} !text-left`}>{g.portfolio}</td>
                {(["net", "value", "gain"] as const).map((k) => (
                  <td key={k} className={td}><Ex title={`${g.portfolio} · ${k === "net" ? "Net investment" : k === "value" ? "Current value" : "Gain"}`} lines={exGlance(g, k)}>{inr(g[k])}</Ex></td>
                ))}
                <td className={td}>{g.xirr == null ? "–" : <Ex title="XIRR" lines={["The rate r that solves Σ dated cash flow ÷ (1 + r)^(days ÷ 365) = 0 over every purchase, redemption and the closing value.", `= ${pct(g.xirr)}`]}>{pct(g.xirr)}</Ex>}</td>
              </tr>
            ))}
          </Table>

          <H>Mutual funds — year wise</H>
          <Table head={["Financial year", "Value as on 31/03", "New investments", "Redemptions and payouts", "XIRR"]}>
            <tr className={`${line} ${hl}`}><td className={`${td} !text-left`}>Since inception</td><td className={td} /><td className={td} /><td className={td} /><td className={td}>{pct(wb.since_xirr)}</td></tr>
            {wb.fy.map((y) => (
              <tr key={y.fy} className={line}>
                <td className={`${td} !text-left`}><Ex title={y.fy} lines={exFy(y)}>{y.fy}</Ex></td>
                <td className={td}>{inr(y.value)}</td><td className={td}>{inr(y.new)}</td><td className={td}>{inr(y.out)}</td><td className={td}>{pct(y.xirr)}{y.abs ? " ^" : ""}</td>
              </tr>
            ))}
            <tr className={hl}><td className={`${td} !text-left`}>Net investment (new less redemptions)</td><td className={td} /><td className={td}>{inr(wb.glance[0]?.net)}</td><td className={td} /><td className={td} /></tr>
          </Table>

          <H>PMS — since inception (as reported by each portfolio manager)</H>
          <Table head={["Strategy", "Contribution", "Portfolio value", "Profit / Loss", "Withdrawal", "Absolute %", "1m / MTD", "3m / QTD", "Since inception", "Benchmark"]}>
            {wb.pms.map((p) => (
              <tr key={String(p["Account"])} className={line}>
                <td className={`${td} !text-left`}><Ex title={String(p["Strategy"])} lines={[`Account ${p["Account"]}`, `Basis: ${p["Basis"]} (as printed, not recomputed)`, `Benchmark: ${p["Benchmark"]}`]}>{String(p["Strategy"])}</Ex></td>
                {["Contribution", "Portfolio value", "Profit / Loss", "Withdrawal"].map((k) => <td key={k} className={td}>{inr(p[k] as number)}</td>)}
                {["Absolute %", "1m / MTD", "3m / QTD", "Since inception (as printed)", "Benchmark since inception"].map((k) => <td key={k} className={td}>{pct(p[k] as number)}</td>)}
              </tr>
            ))}
          </Table>

          <H>Asset allocation movement</H>
          <Table head={["Financial year", "Debt", "Equity", "Hybrid", "PMS", "Total"]}>
            {Object.entries(wb.alloc).map(([fy, a]) => (
              <tr key={fy} className={line}>
                <td className={`${td} !text-left`}>{fy}</td>
                {[a.debt, a.equity, a.hybrid, a.pms, a.debt + a.equity + a.hybrid + a.pms].map((v, i) => <td key={i} className={td}>{pct(v)}</td>)}
              </tr>
            ))}
          </Table>

          <H>Mutual funds — member wise</H>
          <Table head={["Member", "Net investment (Rs)", "Current value (Rs)", "Gain (Rs)", "Return"]}>
            {wb.members.map((m) => (
              <tr key={m.member} className={line}>
                <td className={`${td} !text-left`}>{m.member}</td><td className={td}>{inr(m.net)}</td><td className={td}>{inr(m.value)}</td>
                <td className={td}><Ex title={`${m.member} · Gain`} lines={[`Gain = ₹${inr(m.value)} − ₹${inr(m.net)}`, `= ₹${inr(m.gain)}`]}>{inr(m.gain)}</Ex></td>
                <td className={td}>{pct(m.ret)}{m.abs ? " ^" : ""}</td>
              </tr>
            ))}
          </Table>

          <H>Checks — workbook vs statements</H>
          <Table head={["Check", "Statement", "From transactions", "Difference"]}>
            {wb.checks.map((c) => (
              <tr key={c.check} className={line}>
                <td className={`${td} !text-left`}>{c.check}</td><td className={td}>{inr(c.statement, 2)}</td><td className={td}>{inr(c.ours, 2)}</td>
                <td className={`${td} ${Math.abs(c.diff ?? 0) > 0.5 ? "font-bold text-[#B42318]" : ""}`}>{inr(c.diff, 2)}</td>
              </tr>
            ))}
          </Table>

          {!!report.source_files?.length && (
            <>
              <H>Attached statements</H>
              <ul className="space-y-1 text-[13px]">{report.source_files.map((f) => <li key={f.id}>{f.name} · {(f.size / 1024).toFixed(0)} KB</li>)}</ul>
            </>
          )}
          <div className="mt-4 space-y-0.5 text-[11.5px] italic text-terminal-secondary ">{wb.notes.map((n) => <p key={n}>{n}</p>)}</div>
        </div>
      )}

      {report?.audit_id && !stopped && (
        <section className={`${card} p-5`}>
          <h2 className="text-lg font-bold">Review before issue</h2>
          <p className="mt-1 text-[13px] text-terminal-secondary">
            Checks, independent recomputation, every PDF page, as-on dates and open items for this run. A manual override is recorded with who changed what and why.
          </p>
          <div className="mt-4">
            <XirrReview runId={report.audit_id} />
          </div>
        </section>
      )}
    </div>
  );
}

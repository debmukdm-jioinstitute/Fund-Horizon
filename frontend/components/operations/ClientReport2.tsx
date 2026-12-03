"use client";

import React, { useState } from "react";
import { Ex, PREVIEW_KEY, call } from "./ClientReport";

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
  rows: { name: string; value: number; invested: number; div_payout: number; asset_class?: string }[];
  source_files?: { id: string; name: string; size: number }[]; wb: Wb | null; xirr?: number | null; client?: { name: string; date: string };
  warnings?: string[];
}

const inr = (v: number | null | undefined, d = 0) => (v == null ? "–" : v.toLocaleString("en-IN", { minimumFractionDigits: d, maximumFractionDigits: d }));
const pct = (v: number | null | undefined, d = 2) => (v == null ? "–" : `${(v * 100).toFixed(d)}%`);
const card = "rounded-[10px] border border-[#E4E9EF] dark:border-[#2B3644] bg-white dark:bg-[#171E2A]";
const th = "px-2.5 py-1.5 text-right text-[11.5px] font-bold uppercase tracking-wide text-[#667085] dark:text-[#9AA3B2]";
const td = "px-2.5 py-1.5 text-right tabular-nums text-[13px]";
const hl = "bg-[#FDF1E7] font-bold dark:bg-[#2A2118]";
const line = "border-b border-[#EEF1F5] dark:border-[#242E3D]";
const btnPrimary = "inline-flex items-center gap-1.5 rounded-lg bg-[#006F64] px-3 py-1.5 text-[12.5px] font-semibold text-white hover:bg-[#00554D] disabled:opacity-40";
const btn = "inline-flex items-center gap-1.5 rounded-lg border border-[#E4E9EF] dark:border-[#2B3644] bg-white dark:bg-[#171E2A] px-3 py-1.5 text-[12.5px] font-semibold hover:border-[#006F64] disabled:opacity-40";
const H = ({ children }: { children: React.ReactNode }) => <h3 className="mb-2 mt-5 text-[12px] font-bold uppercase tracking-[0.08em] text-[#006F64] dark:text-[#75E1CE]">{children}</h3>;
const Table = ({ head, children }: { head: string[]; children: React.ReactNode }) => (
  <div className="overflow-x-auto">
    <table className="w-full min-w-[560px]">
      <thead><tr className="border-b border-[#E4E9EF] dark:border-[#2B3644]">{head.map((h, i) => <th key={h} className={`${th} ${i === 0 ? "!text-left" : ""}`}>{h}</th>)}</tr></thead>
      <tbody>{children}</tbody>
    </table>
  </div>
);

export default function ClientReport2({ customerId }: { customerId?: string }) {
  const [report, setReport] = useState<Report | null>(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [files, setFiles] = useState<File[]>([]);
  const [password, setPassword] = useState("");

  const build = async () => {
    if (!files.length) return;
    setBusy(true); setMsg(null);
    try {
      const fd = new FormData();
      files.forEach((f) => fd.append("files", f));
      if (password.trim()) fd.append("password", password.trim());
      const d = await call<Report>("/v2/parse", { method: "POST", body: fd });
      setReport(d);
      setMsg({ ok: true, text: `${d.wb ? `Read ${d.rows.length} holdings from the Summary Report workbook. Every figure below is the workbook's own.` : `Read ${d.rows.length} holding(s) from the uploaded files.`}` });
    } catch (e) { setMsg({ ok: false, text: e instanceof Error ? e.message : "Something went wrong." }); } finally { setBusy(false); }
  };

  // The 1.0 payload without the workbook view; the preview tab has the section ticks, hover details and the PDF download.
  const payload = () => { const { wb, ...r } = report!; void wb; return r; };
  const keepFiles = (l: FileList | File[] | null) => l && setFiles(Array.from(l));

  const preview = () => {
    try { localStorage.setItem(PREVIEW_KEY, JSON.stringify(payload())); } catch { setMsg({ ok: false, text: "Browser storage is full or blocked." }); return; }
    if (!window.open("/backoffice/operations/report-preview", "_blank")) setMsg({ ok: false, text: "Pop-up blocked: allow pop-ups for this site, then click again." });
  };

  const push = async () => {
    if (!report || !customerId) return;
    setBusy(true);
    try {
      await call<{ emailed: boolean }>("/push", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ customer_id: customerId, report: payload(), send_email: false }) });
      setMsg({ ok: true, text: "Saved to the client's CRM record." });
    } catch (e) { setMsg({ ok: false, text: e instanceof Error ? e.message : "Could not save." }); } finally { setBusy(false); }
  };

  const wb = report?.wb;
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
    <div className="space-y-4">
      <div className={`${card} p-5`}>
        <h2 className="text-lg font-bold">Client report 2.0</h2>
        <p className="mt-1 text-[13.5px] text-[#667085] dark:text-[#9AA3B2]">
          Upload any files: the Summary Report workbook, PDF, Word, Excel, PowerPoint, Markdown, CSV, HTML, text or scanned images. A Summary Report workbook is used as it is; every other file is read, or attached to the report.
        </p>
        <div className="mt-3 flex flex-wrap items-center gap-2.5" onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); keepFiles(e.dataTransfer.files); }}>
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border-[1.5px] border-dashed border-[#006F64] bg-[#F4FBF9] px-3.5 py-2 text-[13.5px] font-bold text-[#006F64] dark:bg-[#112220] dark:text-[#75E1CE]">
            {files.length ? `✔ ${files.length} file(s): ${files.map((f) => f.name).join(", ").slice(0, 80)}` : "⬆ Upload or drop files"}
            <input type="file" multiple className="hidden" onChange={(e) => keepFiles(e.target.files)} />
          </label>
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="PDF password (if any)" aria-label="PDF password" className="w-44 rounded-lg border border-[#E4E9EF] bg-white px-2.5 py-2 text-[13px] dark:border-[#2B3644] dark:bg-[#171E2A]" />
          <button className={btnPrimary} disabled={!files.length || busy} onClick={build}>{busy ? "Working…" : "Build report"}</button>
        </div>
        {msg && <p role="status" className={`mt-3 text-[13px] ${msg.ok ? "text-[#147A3D]" : "text-[#B42318]"}`}>{msg.text}</p>}
      </div>

      {report && !wb && (
        <div className={`${card} p-5`}>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold">{report.client?.name || "Client"} · {report.client?.date}</h2>
              <p className="text-[13px] text-[#667085] dark:text-[#9AA3B2]">{report.rows.length} holding(s) · total value ₹{inr(report.rows.reduce((s, r) => s + r.value, 0))}{report.xirr != null ? ` · XIRR ${report.xirr.toFixed(2)}%` : ""}</p>
            </div>
            <div className="flex gap-2">
              <button className={btnPrimary} onClick={preview}>Preview &amp; download PDF</button>
              <button className={btn} disabled={!customerId || busy} onClick={push} title={customerId ? "" : "Pick a client first"}>Save to CRM</button>
            </div>
          </div>
          {(report.warnings ?? []).slice(0, 8).map((w) => <p key={w} className="mt-2 text-[12.5px] text-[#9A6700]">{w}</p>)}
        </div>
      )}

      {wb && report && (
        <div className={`${card} p-5`}>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold">{wb.title}</h2>
              <p className="text-[12.5px] text-[#667085] dark:text-[#9AA3B2]">Fund Horizon | AMFI Registered Mutual Fund Distributor | ARN-345439</p>
            </div>
            <div className="flex gap-2">
              <button className={btnPrimary} onClick={preview}>Preview &amp; download PDF</button>
              <button className={btn} disabled={!customerId || busy} onClick={push} title={customerId ? "" : "Pick a client first"}>Save to CRM</button>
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
                <td className={`${td} !text-left`}><Ex title={String(p["Strategy"])} lines={[`Account ${p["Account"]}`, `Basis: ${p["Basis"]} (as printed by the manager, not recomputed)`, `Benchmark: ${p["Benchmark"]}`]}>{String(p["Strategy"])}</Ex></td>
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
              <H>Supporting statements attached</H>
              <ul className="space-y-1 text-[13px]">{report.source_files.map((f) => <li key={f.id}>{f.name} · {(f.size / 1024).toFixed(0)} KB</li>)}</ul>
            </>
          )}
          <div className="mt-4 space-y-0.5 text-[11.5px] italic text-[#667085] dark:text-[#9AA3B2]">{wb.notes.map((n) => <p key={n}>{n}</p>)}</div>
        </div>
      )}
    </div>
  );
}

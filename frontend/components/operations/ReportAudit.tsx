"use client";

import { Fragment, useCallback, useEffect, useState } from "react";
import { call } from "@/components/operations/ClientReport";

interface AuditFile { name: string; sha256: string; size: number; kind?: string | null; method?: string | null; rows?: number | null; flows?: number | null; error?: string | null }
interface Device { make?: string; model?: string; os?: string; browser?: string; ip?: string }
interface Run {
  id: string; created_at: string; created_by: string | null; created_by_name?: string | null; device?: Device; engine_since?: string | null; client_name: string | null; report_date: string | null; engine: string; current_engine: string;
  files: AuditFile[]; warnings: string[]; verdict: string | null; review_note?: string | null; report_id: string | null;
  summary: { holdings: number; invested: number; value: number; gain: number; abs_ret: number; xirr: number | null };
}
interface Replay { same_result: boolean; engine_then: string; engine_now: string; differences: Record<string, { then: unknown; now: unknown }> }

const inr = (v: number) => v.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const ist = (iso: string) => new Date(iso).toLocaleString("en-GB", { timeZone: "Asia/Kolkata", day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit", hour12: false }).replace(",", "") + " IST";
const dateOnly = (iso: string) => ist(iso).slice(0, 10);
const deviceLine = (d?: Device) => [[d?.make, d?.model].filter(Boolean).join(" "), d?.os, d?.browser].filter(Boolean).join(" · ");
const kb = (n: number) => (n >= 1048576 ? `${(n / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`);
const btn = "inline-flex items-center rounded-lg border border-[#E4E9EF] dark:border-[#2B3644] bg-white dark:bg-[#171E2A] px-3 py-1.5 text-[12.5px] font-semibold hover:border-[#006F64] disabled:opacity-40";
const cell = "border border-[#E4E9EF] dark:border-[#2B3644] px-2 py-1.5";

/** History / audit trail: every upload run with its stored input files, per-file parse result, warnings, totals, engine version and review. */
export default function ReportAudit() {
  const [runs, setRuns] = useState<Run[]>([]);
  const [q, setQ] = useState("");
  const [open, setOpen] = useState<string | null>(null);
  const [note, setNote] = useState("");
  const [replay, setReplay] = useState<Record<string, Replay>>({});
  const [msg, setMsg] = useState("");

  const load = useCallback(() => {
    call<Run[]>(`/audit?limit=200&q=${encodeURIComponent(q)}`).then(setRuns).catch((e) => setMsg(e instanceof Error ? e.message : "Could not load the history."));
  }, [q]);
  useEffect(load, [load]);

  const download = async (f: AuditFile) => {
    try {
      const blob = await call<Blob>(`/audit/files/${f.sha256}`, {}, true);
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob); a.download = f.name; a.click(); URL.revokeObjectURL(a.href);
    } catch (e) { setMsg(e instanceof Error ? e.message : "Download failed."); }
  };
  const review = async (id: string, verdict: "correct" | "incorrect") => {
    await call(`/audit/${id}/review`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ verdict, note }) }).catch((e) => setMsg(e.message));
    setNote(""); load();
  };
  const rerun = async (id: string) => {
    setMsg("Re-running the stored files through the current code…");
    try { setReplay({ ...replay, [id]: await call<Replay>(`/audit/${id}/replay`, { method: "POST" }) }); setMsg(""); } catch (e) { setMsg(e instanceof Error ? e.message : "Replay failed."); }
  };

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="text-[16px] font-bold">History &amp; audit trail</h2>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search client or file name" aria-label="Search history"
          className="rounded-lg border border-[#E4E9EF] dark:border-[#2B3644] bg-white dark:bg-[#171E2A] px-3 py-1.5 text-[13px]" />
        <button type="button" className={btn} onClick={load}>Refresh</button>
        {msg && <span className="text-[12.5px] text-[#9A6700] dark:text-[#F5C451]">{msg}</span>}
      </div>
      <p className="text-[12.5px] text-[#5B6B7A] dark:text-[#9FB0C0]">
        Every upload is kept: the input files, how each was read, the warnings, the totals and the engine version that produced them. Mark a run correct or incorrect, and re-run
        it on the current code to see whether any figure changed.
      </p>
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-[12.5px]">
          <thead>
            <tr className="bg-[#0B2545] text-white">
              {["When", "By", "Client", "Files", "Invested (₹)", "Current value (₹)", "XIRR", "Warnings", "Engine", "Review"].map((h) => <th key={h} className={`${cell} text-left`}>{h}</th>)}
            </tr>
          </thead>
          <tbody>
            {runs.map((r) => (
              <Fragment key={r.id}>
                <tr className="cursor-pointer hover:bg-[#F1F6FB] dark:hover:bg-[#1F2937]" onClick={() => setOpen(open === r.id ? null : r.id)}>
                  <td className={cell}>{ist(r.created_at)}</td>
                  <td className={cell}>
                    <div className="font-semibold">{r.created_by_name || r.created_by || "-"}</div>
                    {r.device && (deviceLine(r.device) || r.device.ip) ? (
                      <div className="text-[11.5px] text-[#5B6B7A] dark:text-[#9FB0C0]">{deviceLine(r.device)}{r.device.ip && <div>IP {r.device.ip}</div>}</div>
                    ) : <div className="text-[11.5px] text-[#5B6B7A] dark:text-[#9FB0C0]">Device not recorded</div>}
                  </td>
                  <td className={cell}>{r.client_name || "-"}</td>
                  <td className={cell}>{r.files.length}</td>
                  <td className={`${cell} text-right`}>{inr(r.summary.invested)}</td>
                  <td className={`${cell} text-right`}>{inr(r.summary.value)}</td>
                  <td className={`${cell} text-right`}>{r.summary.xirr == null ? "NA" : `${r.summary.xirr.toFixed(2)}%`}</td>
                  <td className={cell}>{r.warnings.length}</td>
                  <td className={cell} title={`Engine code ${r.engine}${r.engine === r.current_engine ? "" : `; running code is ${r.current_engine}`}`}>
                    {r.engine === r.current_engine ? "Current version" : "Older version"}
                    {r.engine_since && <div className="text-[11.5px] text-[#5B6B7A] dark:text-[#9FB0C0]">in use from {dateOnly(r.engine_since)}</div>}
                  </td>
                  <td className={cell}>{r.verdict ? (r.verdict === "correct" ? "Correct" : "Incorrect") : "Not reviewed"}</td>
                </tr>
                {open === r.id && (
                  <tr>
                    <td colSpan={10} className={`${cell} bg-[#F8FAFC] dark:bg-[#111827]`}>
                      <div className="space-y-3">
                        <div>
                          <div className="font-bold">Input files (stored)</div>
                          <ul className="mt-1 space-y-1">
                            {r.files.map((f) => (
                              <li key={f.sha256} className="flex flex-wrap items-center gap-2">
                                <button type="button" className={btn} onClick={() => download(f)}>⬇ {f.name}</button>
                                <span>{kb(f.size)} · read as {f.kind || "unknown"} · {f.rows ?? 0} holding(s) · {f.flows ?? 0} dated transaction(s)</span>
                                {f.error && <span className="text-[#B42318] dark:text-[#FF7D86]">{f.error}</span>}
                                <span className="font-mono text-[11px] text-[#5B6B7A] dark:text-[#9FB0C0]">SHA-256 {f.sha256.slice(0, 16)}…</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                        <div>
                          <div className="font-bold">Result</div>
                          <p>{r.summary.holdings} holding(s) · gain ₹{inr(r.summary.gain)} · absolute return {r.summary.abs_ret.toFixed(2)}% · report date {r.report_date || "-"}{r.report_id ? " · saved to the client" : ""}</p>
                        </div>
                        {r.warnings.length > 0 && (
                          <div>
                            <div className="font-bold">Warnings</div>
                            <ul className="list-disc pl-5">{r.warnings.map((w, i) => <li key={i}>{w}</li>)}</ul>
                          </div>
                        )}
                        <div className="flex flex-wrap items-center gap-2">
                          <input value={note} onChange={(e) => setNote(e.target.value)} placeholder="Review note (what was right or wrong)" aria-label="Review note"
                            className="min-w-[260px] flex-1 rounded-lg border border-[#E4E9EF] dark:border-[#2B3644] bg-white dark:bg-[#171E2A] px-3 py-1.5" />
                          <button type="button" className={btn} onClick={() => review(r.id, "correct")}>Mark correct</button>
                          <button type="button" className={btn} onClick={() => review(r.id, "incorrect")}>Mark incorrect</button>
                          <button type="button" className={btn} onClick={() => rerun(r.id)}>Re-run on current code</button>
                        </div>
                        {r.review_note && <p>Review note: {r.review_note}</p>}
                        {replay[r.id] && (
                          <p className={replay[r.id].same_result ? "text-[#147A3D] dark:text-[#6FE3A0]" : "text-[#B42318] dark:text-[#FF7D86]"}>
                            {replay[r.id].same_result
                              ? "Same totals as when the run was made."
                              : `Changed since then: ${Object.entries(replay[r.id].differences).map(([k, v]) => `${k} ${String(v.then)} → ${String(v.now)}`).join("; ")}`}
                          </p>
                        )}
                      </div>
                    </td>
                  </tr>
                )}
              </Fragment>
            ))}
            {runs.length === 0 && <tr><td colSpan={10} className={`${cell} text-center`}>No runs yet. Every upload on the Client report tab is recorded here.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}

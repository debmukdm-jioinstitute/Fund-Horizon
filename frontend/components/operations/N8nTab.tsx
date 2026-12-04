"use client";

import { useCallback, useEffect, useState } from "react";
import { call } from "./ClientReport";

interface PendingFile { sha: string; name: string; size: number; uploaded_at: string; client_name: string; download_url: string }
interface N8nStatus { healthy: boolean; workflow: { name: string; id: string; schedule: string; cron: string }; error: string | null }
interface Run {
  id: string; created_at: string; client_name: string | null; report_date: string | null; report_id: string | null;
  summary: { holdings: number; invested: number; value: number; gain: number; xirr: number | null };
}

const card = "rounded-[10px] border border-[#E4E9EF] dark:border-[#2B3644] bg-white dark:bg-[#171E2A]";
const btn = "inline-flex items-center gap-1.5 rounded-lg border border-[#E4E9EF] dark:border-[#2B3644] bg-white dark:bg-[#171E2A] px-3 py-1.5 text-[12.5px] font-semibold text-[#172033] dark:text-[#EDF1F6] hover:border-[#006F64] hover:text-[#006F64] disabled:opacity-40";
const btnPrimary = "inline-flex items-center gap-1.5 rounded-lg bg-[#006F64] px-3 py-1.5 text-[12.5px] font-semibold text-white hover:bg-[#00554D] disabled:opacity-40";
const H = ({ children }: { children: React.ReactNode }) => <h3 className="mb-2 text-[12px] font-bold uppercase tracking-[0.08em] text-[#006F64] dark:text-[#75E1CE]">{children}</h3>;
const ist = (iso: string) => new Date(iso).toLocaleString("en-GB", { timeZone: "Asia/Kolkata", day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit", hour12: false }).replace(",", "") + " IST";
const inr = (v: number) => v.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const kb = (n: number) => (n >= 1048576 ? `${(n / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`);

/** n8n tab: is the monthly report automation running, what is waiting for it, and run it now. */
export default function N8nTab() {
  const [status, setStatus] = useState<N8nStatus | null>(null);
  const [pending, setPending] = useState<PendingFile[]>([]);
  const [lastSent, setLastSent] = useState<Run | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [s, p, runs] = await Promise.all([
        call<N8nStatus>("/n8n-status"),
        call<{ files: PendingFile[] }>("/pending-statements"),
        call<Run[]>("/audit?limit=50"),
      ]);
      setStatus(s);
      setPending(p.files ?? []);
      setLastSent(runs.find((r) => r.report_id) ?? null);
    } catch (e) {
      setMsg({ ok: false, text: e instanceof Error ? e.message : "Could not load the n8n tab." });
    } finally {
      setLoading(false);
    }
  }, []);
  useEffect(() => { load(); }, [load]);

  const runNow = async () => {
    setRunning(true); setMsg(null);
    try {
      const d = await call<{ started: boolean; error?: string }>("/run-monthly-now", { method: "POST" });
      if (d.started) {
        setMsg({ ok: true, text: "Monthly report run started. It will work through the pending files and email each report. Check the run log in a few minutes." });
      } else {
        setMsg({ ok: false, text: d.error || "n8n did not start the run." });
      }
    } catch (e) {
      setMsg({ ok: false, text: e instanceof Error ? e.message : "Could not start the run." });
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className={`${card} p-5`}>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-lg font-bold">n8n — monthly client reports</h2>
          <button type="button" className={btn} onClick={load} disabled={loading}>Refresh</button>
        </div>
        <p className="mt-1 text-[13px] text-[#667085] dark:text-[#9AA3B2]">
          n8n runs the monthly report automatically. Upload statements on the Client report 2.0 tab and they wait here for the next run.
        </p>
        {msg && <p role="status" className={`mt-3 text-[13px] ${msg.ok ? "text-[#147A3D] dark:text-[#6EE7A0]" : "text-[#B42318] dark:text-[#FF7D86]"}`}>{msg.text}</p>}
      </div>

      <div className={`${card} p-5`}>
        <H>Status</H>
        {loading && !status ? (
          <p className="text-[13px] text-[#667085] dark:text-[#9AA3B2]">Checking n8n…</p>
        ) : status ? (
          <div className="space-y-1 text-[13px]">
            <p>
              <span className={`font-bold ${status.healthy ? "text-[#147A3D] dark:text-[#6EE7A0]" : "text-[#B42318] dark:text-[#FF7D86]"}`}>
                {status.healthy ? "n8n is running" : "n8n is not reachable"}
              </span>
              {!status.healthy && status.error ? ` — ${status.error}` : ""}
            </p>
            <p>Workflow: <b>{status.workflow.name}</b></p>
            <p>Scheduled run: {status.workflow.schedule} (3rd of every month at 07:00 IST).</p>
          </div>
        ) : (
          <p className="text-[13px] text-[#B42318] dark:text-[#FF7D86]">Could not check n8n.</p>
        )}
      </div>

      <div className={`${card} p-5`}>
        <H>Waiting for the monthly run ({pending.length})</H>
        {loading ? (
          <p className="text-[13px] text-[#667085] dark:text-[#9AA3B2]">Loading…</p>
        ) : pending.length === 0 ? (
          <p className="text-[13px] text-[#667085] dark:text-[#9AA3B2]">Nothing pending. Upload statements on the Client report 2.0 tab and they will wait here.</p>
        ) : (
          <ul className="space-y-1.5 text-[13px]">
            {pending.map((f) => (
              <li key={f.sha} className="flex flex-wrap items-center gap-2">
                <span className="font-semibold">{f.client_name || "Client not named yet"}</span>
                <span>{f.name}</span>
                <span className="text-[#667085] dark:text-[#9AA3B2]">{kb(f.size)} · uploaded {ist(f.uploaded_at)}</span>
              </li>
            ))}
          </ul>
        )}
        <div className="mt-4">
          <button type="button" className={btnPrimary} onClick={runNow} disabled={running || loading}>
            {running ? "Starting the run…" : "Run monthly report now"}
          </button>
          <p className="mt-2 text-[12.5px] text-[#667085] dark:text-[#9AA3B2]">
            Runs the same monthly report now instead of waiting for the 3rd. Files that fail a check are skipped and the owner is told.
          </p>
        </div>
      </div>

      <div className={`${card} p-5`}>
        <H>Last report sent</H>
        {loading ? (
          <p className="text-[13px] text-[#667085] dark:text-[#9AA3B2]">Loading…</p>
        ) : lastSent ? (
          <div className="space-y-1 text-[13px]">
            <p><b>{lastSent.client_name || "Client"}</b> · report date {lastSent.report_date || "—"}</p>
            <p>Sent {ist(lastSent.created_at)} · {lastSent.summary.holdings} holding(s) · current value ₹{inr(lastSent.summary.value)}</p>
          </div>
        ) : (
          <p className="text-[13px] text-[#667085] dark:text-[#9AA3B2]">No report has been sent yet.</p>
        )}
      </div>
    </div>
  );
}

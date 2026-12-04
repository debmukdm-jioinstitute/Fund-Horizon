"use client";

import { ResearchFrame, label as monoLabel, limeBtn, limeStyle } from "@/components/backoffice/PerspectiveHome";
import { useEffect, useState } from "react";
import EmailDialog from "@/components/crm/EmailDialog";
import { fetchOutbox, type OutboxRow } from "@/lib/crmEmail";

const muted = "text-[#667085] dark:text-[#9AA6B8]";
const ink = "text-[#172033] dark:text-[#EDF1F6]";
const PAGE = 50;

export default function SentEmailsPage() {
  const [rows, setRows] = useState<OutboxRow[]>([]);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [composing, setComposing] = useState(false);
  const [selected, setSelected] = useState<OutboxRow | null>(null);

  const load = (offset: number) => {
    setLoading(true);
    fetchOutbox(offset, PAGE)
      .then((r) => { setRows((cur) => (offset ? [...cur, ...r.rows] : r.rows)); setTotal(r.total); setError(null); })
      .catch((e) => setError(e instanceof Error ? e.message : "Could not load sent emails."))
      .finally(() => setLoading(false));
  };
  useEffect(() => load(0), []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setSelected(null);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  return (
    <ResearchFrame badge="Sent emails" title="Sent emails" subtitle="Email any client or any address, with attachments. Click any email to view full contents."
      back={{ label: "Operations", href: "/backoffice/operations" }}
      actions={<button type="button" onClick={() => setComposing(true)} className={limeBtn} style={limeStyle}>Compose email</button>}>
      {composing && <EmailDialog onClose={() => setComposing(false)} onSent={() => load(0)} />}
      {error && <p role="alert" className="text-[13px] text-[#B42318] dark:text-[#FF7D86]">{error}</p>}
      <div className="overflow-x-auto border border-terminal-border bg-terminal-surface text-terminal-primary">
        <table className="w-full min-w-[560px] text-left text-[13.5px]" aria-label="Sent emails">
          <thead><tr>{["Sent", "Client", "Subject", "Details"].map((h) => <th key={h} className={`px-4 py-3 ${monoLabel}`}>{h}</th>)}</tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr
                key={r.id}
                tabIndex={0}
                role="button"
                aria-label={`View email: ${r.subject}`}
                onClick={() => setSelected(r)}
                onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && (e.preventDefault(), setSelected(r))}
                className="cursor-pointer border-t border-terminal-border align-top transition-colors hover:bg-terminal-surface focus:bg-terminal-surface focus:outline-none"
              >
                <td className="whitespace-nowrap px-4 py-3">{new Date(r.created_at).toLocaleString("en-GB", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit", timeZone: "Asia/Kolkata" })}</td>
                <td className="px-4 py-3">{r.customer_name ?? "—"}</td>
                <td className="px-4 py-3 text-terminal-accent">{r.subject}</td>
                <td className="px-4 py-3 text-terminal-secondary">{(r.body ?? "").split("\n\n").filter((p) => p.startsWith("Attachments:") || p.startsWith("Scheduled for")).join(" · ") || "—"}</td>
              </tr>
            ))}
            {!loading && rows.length === 0 && <tr><td colSpan={4} className="px-4 py-8 text-center text-terminal-secondary">No emails sent yet.</td></tr>}
          </tbody>
        </table>
      </div>
      {rows.length < total && <button type="button" disabled={loading} onClick={() => load(rows.length)} className="bg-terminal-accent px-5 py-3 text-[15px] text-white disabled:opacity-50">{loading ? "Loading…" : "Load more"}</button>}

      {selected && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm"
          onMouseDown={(e) => e.target === e.currentTarget && setSelected(null)}
          role="dialog"
          aria-modal="true"
          aria-labelledby="email-view-title"
        >
          <div className="w-full max-w-xl rounded-xl border border-[#E4E9EF] dark:border-[#2B3644] bg-white dark:bg-[#171E2A] p-5 shadow-2xl">
            <div className="flex items-start justify-between gap-3 border-b border-[#E4E9EF] dark:border-[#2B3644] pb-3">
              <div>
                <h2 id="email-view-title" className={`text-lg font-bold ${ink}`}>{selected.subject || "(No subject)"}</h2>
                <div className={`mt-1 text-xs ${muted}`}>
                  To: <strong className={ink}>{selected.customer_name ?? "Client"}</strong> · {new Date(selected.created_at).toLocaleString("en-GB", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit", timeZone: "Asia/Kolkata" })} IST
                </div>
              </div>
              <button
                type="button"
                onClick={() => setSelected(null)}
                className={`rounded-lg p-1.5 text-sm font-bold ${muted} hover:bg-[#F2F4F7] dark:hover:bg-[#222C3D]`}
                aria-label="Close"
              >
                ✕
              </button>
            </div>
            <div className="mt-4 max-h-[60vh] overflow-y-auto pr-1">
              <div className={`whitespace-pre-wrap text-[13.5px] leading-relaxed ${ink}`}>
                {selected.body || "No message content."}
              </div>
            </div>
            <div className="mt-4 flex justify-end border-t border-[#E4E9EF] dark:border-[#2B3644] pt-3">
              <button
                type="button"
                onClick={() => setSelected(null)}
                className="rounded-lg border border-[#E4E9EF] dark:border-[#2B3644] px-4 py-1.5 text-xs font-semibold hover:bg-[#F2F4F7] dark:hover:bg-[#222C3D]"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </ResearchFrame>
  );
}

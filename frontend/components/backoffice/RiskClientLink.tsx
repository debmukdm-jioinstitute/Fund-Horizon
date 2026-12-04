"use client";

import React, { useState } from "react";
import Link from "next/link";
import { crmRaw } from "@/lib/crmApi";

/** Makes a fresh one-off risk-profiling link per client. The client's CRM lead is created at the same time, so follow-up starts at once. */
export default function RiskClientLink() {
  const [f, setF] = useState({ name: "", mobile: "", email: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [made, setMade] = useState<{ url: string; leadId: string; days: number } | null>(null);
  const [copied, setCopied] = useState(false);
  const set = (k: keyof typeof f, v: string) => setF((p) => ({ ...p, [k]: v }));

  async function generate(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setCopied(false);
    setBusy(true);
    try {
      const body = { name: f.name.trim(), mobile: f.mobile.trim() || null, email: f.email.trim() || null };
      const r = await crmRaw<{ lead_id: string; path: string; days: number }>("/risk-links", { method: "POST", body: JSON.stringify(body) });
      setMade({ url: `${window.location.origin}${r.path}`, leadId: r.lead_id, days: r.days });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create the link.");
    } finally {
      setBusy(false);
    }
  }

  const copy = async () => {
    if (!made) return;
    await navigator.clipboard.writeText(made.url);
    setCopied(true);
  };
  const first = f.name.trim().split(" ")[0];
  const msg = `Hi ${first}, please complete your short risk profile for Fund Horizon here: ${made?.url ?? ""} (link works once, valid ${made?.days ?? 14} days).`;
  const wa = `https://wa.me/${f.mobile.replace(/\D/g, "").replace(/^(\d{10})$/, "91$1")}?text=${encodeURIComponent(msg)}`;
  const label = "block text-xs font-medium";

  return (
    <section className="terminal-panel mx-auto mt-4 max-w-[980px] space-y-3 p-4 text-terminal-primary" aria-label="Send to client">
      <div>
        <h2 className="text-base font-semibold">Send to client</h2>
        <p className="text-xs text-terminal-secondary">
          A fresh link for each client. They see only the risk profile page; their answers and details are saved to your CRM as a lead with a follow-up.
        </p>
      </div>
      <form onSubmit={generate} className="grid gap-3 sm:grid-cols-[1.4fr_1fr_1.4fr_auto] sm:items-end">
        <label className={label}>Client name<input required minLength={2} value={f.name} onChange={(e) => set("name", e.target.value)} className="terminal-input mt-1 w-full" /></label>
        <label className={label}>Mobile (optional)<input type="tel" value={f.mobile} onChange={(e) => set("mobile", e.target.value)} className="terminal-input mt-1 w-full" /></label>
        <label className={label}>Email (optional)<input type="email" value={f.email} onChange={(e) => set("email", e.target.value)} className="terminal-input mt-1 w-full" /></label>
        <button disabled={busy} className="terminal-btn-accent h-9 px-4 text-sm disabled:opacity-50">{busy ? "Creating…" : "Create link"}</button>
      </form>
      {error && <div role="alert" className="rounded-lg border border-[#B42332]/40 bg-[#B42332]/5 p-2.5 text-xs text-[#B42332]">{error}</div>}
      {made && (
        <div className="space-y-2 border-t border-terminal-border pt-3">
          <div className="flex flex-wrap gap-2">
            <input readOnly value={made.url} onFocus={(e) => e.currentTarget.select()} aria-label="Client link" className="terminal-input min-w-0 flex-1 text-xs" />
            <button type="button" onClick={copy} className="terminal-btn h-9 px-3 text-sm">{copied ? "Copied" : "Copy link"}</button>
            <a href={wa} target="_blank" rel="noreferrer" className="terminal-btn h-9 px-3 text-sm">WhatsApp</a>
            <Link href={`/backoffice/crm/leads/${made.leadId}`} className="terminal-btn h-9 px-3 text-sm">Open lead in CRM</Link>
          </div>
          <p className="text-xs text-terminal-secondary">Works once and expires in {made.days} days. Create a new link to resend.</p>
        </div>
      )}
    </section>
  );
}

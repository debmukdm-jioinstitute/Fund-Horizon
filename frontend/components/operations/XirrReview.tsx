"use client";

import React, { useCallback, useEffect, useState } from "react";

type ComparisonData = {
  holdings: {
    name: string;
    platform: string | null;
    printed_xirr: number | null;
    our_xirr: number | null;
    gap: number | null;
    over_threshold: boolean;
    variance_warning: boolean;
  }[];
  fundsindia: { compared: number; differed: number; note: string };
  reconciliation: { step: number; label: string; xirr: number | null; change_from_previous: number | null }[];
};

type ReviewData = {
  run_id: string;
  client_name: string | null;
  report_date: string | null;
  verdict: string | null;
  checks: { name: string; failures: number }[];
  checks_all_zero: boolean;
  recomputation: {
    recomputed: { invested: number; value: number; gain: number };
    stored: Record<string, unknown> | null;
    differences: Record<string, { stored: unknown; recomputed: unknown }>;
    matches: boolean;
  };
  pages: { key: string; title: string; pages: [number, number] | null }[];
  as_on_dates: {
    report_date: string | null;
    nav_dates: string[];
    pms_value_dates: string[];
    inception: string | null;
  };
  open_items: string[];
  overrides: {
    id: string;
    field: string;
    old_value: unknown;
    new_value: unknown;
    reason: string;
    changed_by: string | null;
    changed_at: string;
  }[];
};

/**
 * Step 11 review screen for the Client XIRR Summary Report.
 * WIRING POINT (ClientReport2.tsx, owned by another builder): render
 * <XirrReview runId={audit_id} /> in the review/audit view.
 */
export default function XirrReview({ runId }: { runId: string }) {
  const [data, setData] = useState<ReviewData | null>(null);
  const [comparison, setComparison] = useState<ComparisonData | null>(null);
  const [error, setError] = useState("");
  const [field, setField] = useState("");
  const [oldValue, setOldValue] = useState("");
  const [newValue, setNewValue] = useState("");
  const [reason, setReason] = useState("");
  const [msg, setMsg] = useState("");

  const load = useCallback(async () => {
    setError("");
    const res = await fetch(`/api/backoffice/client-report/xirr/review/${runId}`);
    if (!res.ok) {
      setError(res.status === 404 ? "Run not found." : "Could not load the review.");
      return;
    }
    setData(await res.json());
    const comp = await fetch(`/api/backoffice/client-report/xirr/review/${runId}/comparison`);
    if (comp.ok) setComparison(await comp.json());
  }, [runId]);

  useEffect(() => {
    load();
  }, [load]);

  const submitOverride = async () => {
    setMsg("");
    const res = await fetch(`/api/backoffice/client-report/xirr/review/${runId}/override`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ field, old_value: oldValue, new_value: newValue, reason }),
    });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      setMsg(body.detail || "Override was not saved.");
      return;
    }
    setField("");
    setOldValue("");
    setNewValue("");
    setReason("");
    setMsg("Override recorded.");
    load();
  };

  if (error) return <p className="text-sm text-red-700">{error}</p>;
  if (!data) return <p className="text-sm text-gray-500">Loading review…</p>;

  return (
    <div className="space-y-4 text-sm">
      <h3 className="text-base font-semibold">
        Review before issue{data.client_name ? ` · ${data.client_name}` : ""}
      </h3>
      <p>
        Checks:{" "}
        {data.checks_all_zero ? (
          <span className="font-semibold text-green-700">all zero</span>
        ) : (
          <span className="font-semibold text-red-700">not all zero</span>
        )}{" "}
        · Independent recomputation:{" "}
        {data.recomputation.matches ? (
          <span className="font-semibold text-green-700">matches</span>
        ) : (
          <span className="font-semibold text-red-700">does not match</span>
        )}
      </p>
      <ul className="list-disc pl-5">
        {data.checks.map((c) => (
          <li key={c.name}>
            {c.name}: {c.failures} failure(s)
          </li>
        ))}
        {data.checks.length === 0 && <li>No checks recorded for this run.</li>}
      </ul>
      <p>
        Recomputed from the rows: invested ₹{data.recomputation.recomputed.invested.toLocaleString("en-IN")}, value ₹
        {data.recomputation.recomputed.value.toLocaleString("en-IN")}, gain ₹
        {data.recomputation.recomputed.gain.toLocaleString("en-IN")}.
      </p>
      <div>
        <p className="font-semibold">Pages</p>
        <ul className="list-disc pl-5">
          {data.pages.map((p) => (
            <li key={p.key}>{p.title}</li>
          ))}
        </ul>
      </div>
      <p>
        As on: report date {data.as_on_dates.report_date || "not stated"}
        {data.as_on_dates.nav_dates.length > 0 && ` · NAV dates ${data.as_on_dates.nav_dates.join(", ")}`}
        {data.as_on_dates.pms_value_dates.length > 0 &&
          ` · PMS value dates ${data.as_on_dates.pms_value_dates.join(", ")}`}
      </p>
      {data.open_items.length > 0 && (
        <div>
          <p className="font-semibold">Still open</p>
          <ul className="list-disc pl-5">
            {data.open_items.map((item, i) => (
              <li key={i}>{item}</li>
            ))}
          </ul>
        </div>
      )}
      {comparison && (
        <div>
          <p className="font-semibold">Platform comparison</p>
          <ul className="list-disc pl-5">
            {comparison.reconciliation.map((line) => (
              <li key={line.step}>
                {line.label}: {line.xirr === null ? "N/A" : `${line.xirr.toFixed(2)}%`}
                {line.change_from_previous !== null && ` (${line.change_from_previous > 0 ? "+" : ""}${line.change_from_previous.toFixed(2)} points)`}
              </li>
            ))}
          </ul>
          {comparison.fundsindia.note && <p className="mt-1">{comparison.fundsindia.note}</p>}
          <ul className="mt-1 list-disc pl-5">
            {comparison.holdings.map((h) => (
              <li key={h.name}>
                {h.name}: printed {h.printed_xirr === null ? "N/A" : `${h.printed_xirr.toFixed(2)}%`} · ours{" "}
                {h.our_xirr === null ? "N/A" : `${h.our_xirr.toFixed(2)}%`}
                {h.gap !== null && ` · gap ${h.gap.toFixed(2)} points`}
                {h.over_threshold && " · over 0.10 points"}
              </li>
            ))}
          </ul>
        </div>
      )}
      <div>
        <p className="font-semibold">Manual override (audited)</p>
        <div className="mt-1 flex flex-wrap gap-2">
          <input className="rounded border px-2 py-1" placeholder="Field" value={field} onChange={(e) => setField(e.target.value)} />
          <input className="rounded border px-2 py-1" placeholder="Old value" value={oldValue} onChange={(e) => setOldValue(e.target.value)} />
          <input className="rounded border px-2 py-1" placeholder="New value" value={newValue} onChange={(e) => setNewValue(e.target.value)} />
          <input className="rounded border px-2 py-1" placeholder="Why" value={reason} onChange={(e) => setReason(e.target.value)} />
          <button className="rounded bg-green-800 px-3 py-1 text-white" onClick={submitOverride}>
            Record override
          </button>
        </div>
        {msg && <p className="mt-1">{msg}</p>}
        <ul className="mt-2 list-disc pl-5">
          {data.overrides.map((o) => (
            <li key={o.id}>
              {o.field}: {String(o.old_value)} to {String(o.new_value)} · {o.reason} · {o.changed_by || "unknown"} · {o.changed_at}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

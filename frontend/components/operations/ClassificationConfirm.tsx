"use client";

import React, { useState } from "react";

// XIRR report, methodology step 5: confirm screen for scheme names the
// classification table cannot place. Staff check each name against AMFI, pick
// its sub-category, and the confirmed classification is saved as a rule
// (backend/app/report/xirr/rules.py), not a one-off. Until every name is
// confirmed the report stays stopped: nothing here invents a category.
//
// Wiring (ClientReport2.tsx, which owns this screen's parent): render this
// component after the upload section and before the `{report && !wb && ...}`
// summary block, only when the parse result carries unmatched names, e.g.
//   {report?.unmatched?.length ? (
//     <ClassificationConfirm
//       unmatched={report.unmatched}
//       onConfirm={async (rules) => {
//         await call("/v2/classify/confirm", { method: "POST",
//           headers: { "Content-Type": "application/json" },
//           body: JSON.stringify({ rules }) });
//         build(); // re-run the parse now that the names are confirmed
//       }}
//     />
//   ) : null}
// and keep the Preview / Save buttons disabled until `onConfirm` has run.
// `unmatched` comes from the parse endpoint (commit 2/3 surface); this
// component takes the list as props and does not fetch it itself.

export type AssetClass = "Debt" | "Equity" | "Hybrid" | "Commodity" | "PMS";

export interface UnmatchedScheme {
  name: string;
  /** Hint from the table, if it came close. Shown as a suggestion only, never applied. */
  suggestion?: { subcategory: string; assetClass: AssetClass } | null;
}

export interface ConfirmedRule {
  schemeName: string;
  pattern: string;
  subcategory: string;
  assetClass: AssetClass;
}

interface Props {
  unmatched: UnmatchedScheme[];
  onConfirm: (rules: ConfirmedRule[]) => void | Promise<void>;
  onCancel?: () => void;
  busy?: boolean;
}

// Sub-categories from the ordered classification table, grouped by class.
const OPTIONS: { subcategory: string; assetClass: AssetClass }[] = [
  { subcategory: "Liquid", assetClass: "Debt" },
  { subcategory: "Money Market", assetClass: "Debt" },
  { subcategory: "Gilt", assetClass: "Debt" },
  { subcategory: "Banking and PSU", assetClass: "Debt" },
  { subcategory: "Large Cap", assetClass: "Equity" },
  { subcategory: "Large & Mid Cap", assetClass: "Equity" },
  { subcategory: "Multi Cap", assetClass: "Equity" },
  { subcategory: "Flexi Cap", assetClass: "Equity" },
  { subcategory: "Mid Cap", assetClass: "Equity" },
  { subcategory: "Small Cap", assetClass: "Equity" },
  { subcategory: "Focused", assetClass: "Equity" },
  { subcategory: "Value", assetClass: "Equity" },
  { subcategory: "Contra", assetClass: "Equity" },
  { subcategory: "ELSS (Tax Saver)", assetClass: "Equity" },
  { subcategory: "Sectoral / Thematic", assetClass: "Equity" },
  { subcategory: "Aggressive Hybrid", assetClass: "Hybrid" },
  { subcategory: "Multi Asset Allocation", assetClass: "Hybrid" },
  { subcategory: "Gold / Silver FoF", assetClass: "Commodity" },
  { subcategory: "PMS", assetClass: "PMS" },
];

const ASSET_CLASSES: AssetClass[] = ["Debt", "Equity", "Hybrid", "Commodity", "PMS"];

const card = " border border-terminal-border bg-terminal-surface ";
const btnPrimary = "inline-flex items-center gap-1.5 bg-terminal-accent px-3 py-1.5 text-[12.5px] font-semibold text-terminal-bg hover:opacity-90 disabled:opacity-40";
const btn = "inline-flex items-center gap-1.5 border border-terminal-border bg-terminal-surface px-3 py-1.5 text-[12.5px] font-semibold hover:border-terminal-accent disabled:opacity-40";

export default function ClassificationConfirm({ unmatched, onConfirm, onCancel, busy }: Props) {
  const [picked, setPicked] = useState<Record<string, string>>(() =>
    Object.fromEntries(unmatched.map((u) => [u.name, u.suggestion?.subcategory ?? ""])),
  );
  const [classes, setClasses] = useState<Record<string, AssetClass>>(() =>
    Object.fromEntries(unmatched.map((u) => [u.name, u.suggestion?.assetClass ?? "Equity" as AssetClass])),
  );
  const done = unmatched.length > 0 && unmatched.every((u) => picked[u.name]);

  const confirm = async () => {
    if (!done) return;
    const rules: ConfirmedRule[] = unmatched.map((u) => ({
      schemeName: u.name,
      // Exact-name pattern: a confirmed rule must never leak onto another scheme.
      pattern: `^${u.name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}$`,
      subcategory: picked[u.name],
      assetClass: classes[u.name],
    }));
    await onConfirm(rules);
  };

  return (
    <div className={`${card} p-5`}>
      <h2 className="text-lg font-bold">Confirm scheme categories</h2>
      <p className="mt-1 text-[13px] text-terminal-secondary">
        {unmatched.length} scheme{unmatched.length === 1 ? "" : "s"} could not be classified. Check each name
        against AMFI, then pick its sub-category. The report stays stopped until every name is confirmed.
      </p>
      <div className="mt-4 space-y-3">
        {unmatched.map((u) => (
          <div key={u.name} className="grid gap-2 border-b border-[#EEF1F5] pb-3 dark:border-[#242E3D] md:grid-cols-[1fr_220px_140px]">
            <div>
              <p className="break-words text-[13.5px] font-semibold">{u.name}</p>
              {u.suggestion && (
                <p className="mt-0.5 text-[12px] text-terminal-secondary">
                  Suggestion only, not applied: {u.suggestion.subcategory} ({u.suggestion.assetClass})
                </p>
              )}
            </div>
            <label className="block text-[12px] font-semibold text-terminal-secondary">
              Sub-category
              <select
                value={picked[u.name] ?? ""}
                onChange={(e) => {
                  const opt = OPTIONS.find((o) => o.subcategory === e.target.value);
                  setPicked((p) => ({ ...p, [u.name]: e.target.value }));
                  if (opt) setClasses((c) => ({ ...c, [u.name]: opt.assetClass }));
                }}
                className="mt-1 w-full border border-terminal-border bg-terminal-surface px-2 py-1.5 text-[13px] font-normal text-terminal-text"
              >
                <option value="">Pick a sub-category</option>
                {OPTIONS.map((o) => (
                  <option key={o.subcategory} value={o.subcategory}>{o.subcategory} ({o.assetClass})</option>
                ))}
              </select>
            </label>
            <label className="block text-[12px] font-semibold text-terminal-secondary">
              Asset class
              <select
                value={classes[u.name] ?? "Equity"}
                onChange={(e) => setClasses((c) => ({ ...c, [u.name]: e.target.value as AssetClass }))}
                className="mt-1 w-full border border-terminal-border bg-terminal-surface px-2 py-1.5 text-[13px] font-normal text-terminal-text"
              >
                {ASSET_CLASSES.map((a) => (
                  <option key={a} value={a}>{a}</option>
                ))}
              </select>
            </label>
          </div>
        ))}
      </div>
      <div className="mt-4 flex flex-wrap gap-2">
        <button className={btnPrimary} disabled={!done || busy} onClick={confirm}>
          {busy ? "Saving…" : `Confirm ${unmatched.length} scheme${unmatched.length === 1 ? "" : "s"} and continue`}
        </button>
        {onCancel && <button className={btn} disabled={busy} onClick={onCancel}>Cancel</button>}
      </div>
    </div>
  );
}

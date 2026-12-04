"use client";

import React, { useState } from "react";
import { apiBlob } from "@/lib/apiGet";
import { DEFAULT_PAGE_SIZE } from "@/lib/pagination";

export interface Overlap { funds: { code: string; name: string }[]; matrix: (number | null)[][]; bands: { max: number | null; color: string; label: string }[]; as_of: string[] }
export interface OverlapTable { title: string; rows: Record<string, string | number | null>[]; note: string; as_of: string; overlap: Overlap }

const SIZES = [10, 25, 50, DEFAULT_PAGE_SIZE, 0];
const btn = "inline-flex items-center gap-1.5 rounded-lg border border-[#E4E9EF] dark:border-[#2B3644] bg-white dark:bg-[#171E2A] px-3 py-1.5 text-[12.5px] font-semibold hover:border-[#006F64] disabled:opacity-40";
const field = "rounded-lg border border-[#E4E9EF] dark:border-[#2B3644] bg-white dark:bg-[#171E2A] px-2.5 py-1.5 text-[13.5px]";
const hd = "px-3 py-2.5 text-left text-[12px] font-bold text-[#415D8D] dark:text-[#9DB4DA]";
/** Python-style number text, as the report shows it: 22.9, 0.0, 1.26. */
export const num = (v: number | null | undefined) => (v == null ? "-" : Number.isInteger(v) ? v.toFixed(1) : String(v));
export const bandColor = (v: number, bands: Overlap["bands"]) => bands.find((b) => b.max == null || v <= b.max)!.color;
const reportDate = () => new Date().toLocaleDateString("en-GB", { timeZone: "Asia/Kolkata" }).replace(/\//g, "-");

export default function OverlapReport({ t }: { t: OverlapTable }) {
  const o = t.overlap;
  const [size, setSize] = useState(DEFAULT_PAGE_SIZE);
  const [page, setPage] = useState(0);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const shown = size === 0 ? t.rows : t.rows.slice(page * size, page * size + size);
  const pages = size === 0 ? 1 : Math.max(1, Math.ceil(t.rows.length / size));
  const date = reportDate();

  const pdf = async () => {
    setBusy(true); setErr("");
    try {
      const blob = await apiBlob("/api/backoffice/mutual-funds/tools/overlap/pdf", { codes: o.funds.map((f) => f.code) });
      const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "Multiple Schemes Overlap.pdf"; a.click(); URL.revokeObjectURL(a.href);
    } catch (e) { setErr(e instanceof Error ? e.message : "Could not create the PDF."); } finally { setBusy(false); }
  };
  const csv = () => {
    const esc = (v: unknown) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const head = ["Funds Overlap", ...o.funds.map((f) => f.name)];
    const m = o.funds.map((f, i) => [f.name, ...o.matrix[i].map((v) => (v == null ? "-" : `${num(v)}%`))]);
    const h = [["Company Name", ...o.funds.map((f) => `${f.name} Holdings (%)`)], ...t.rows.map((r) => [r.scheme, ...o.funds.map((f) => num(r[f.code] as number))])];
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([[head, ...m, [], ...h].map((r) => r.map(esc).join(",")).join("\n")], { type: "text/csv" }));
    a.download = "Multiple Schemes Overlap.csv"; a.click(); URL.revokeObjectURL(a.href);
  };

  return (
    <div className="space-y-5 rounded-[10px] border border-[#E4E9EF] dark:border-[#2B3644] bg-white dark:bg-[#171E2A] p-5">
      <div className="flex flex-wrap items-end justify-between gap-3 border-t border-black pt-3 dark:border-white/60">
        <h3 className="text-[22px] font-normal text-[#345D94] dark:text-[#9DB4DA]">{t.title}</h3>
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[13px] font-bold">Report Dt: {date}</span>
          <button type="button" className={btn} onClick={csv}>Excel (CSV)</button>
          <button type="button" className={btn} onClick={pdf} disabled={busy}>{busy ? "Preparing…" : "PDF"}</button>
        </div>
      </div>
      {err && <p role="alert" className="text-[12.5px] font-medium text-[#B42318]">{err}</p>}

      <div className="overflow-x-auto">
        <table aria-label="Funds overlap" className="w-full border-collapse border border-[#5783AD] text-[13px]">
          <thead><tr className="border-b-[3px] border-[#DEE2E6]"><th className={hd}>Funds Overlap</th>{o.funds.map((f) => <th key={f.code} className={hd}>{f.name}</th>)}</tr></thead>
          <tbody>
            {o.funds.map((f, i) => (
              <tr key={f.code}>
                <th scope="row" className="whitespace-nowrap border border-black px-3 py-3 text-left font-normal text-black dark:text-white dark:border-white/60">{f.name}</th>
                {o.matrix[i].map((v, j) => (
                  <td key={o.funds[j].code} data-testid={v == null ? undefined : `ov-${i}-${j}`} style={v == null ? undefined : { backgroundColor: bandColor(v, o.bands) }}
                    className={`border-b border-dotted border-black px-3 py-3 text-center tabular-nums ${v == null ? "font-bold" : "text-black"}`}>{v == null ? "-" : `${num(v)}%`}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="overflow-x-auto">
        <table aria-label="Overlap range colours" className="border-collapse border border-black text-[12px] dark:border-white/60">
          <tbody>
            <tr><th scope="row" className="border border-black px-4 py-2.5 font-bold dark:border-white/60">Range (%)</th>{o.bands.map((b) => <td key={b.label} className="border border-black px-3 py-2.5 text-center dark:border-white/60">{b.label}</td>)}</tr>
            <tr><th scope="row" className="border border-black px-4 py-4 font-bold dark:border-white/60">Color</th>{o.bands.map((b) => <td key={b.label} style={{ backgroundColor: b.color }} className="border border-black dark:border-white/60" />)}</tr>
          </tbody>
        </table>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 text-[12.5px]">
        <label className="flex items-center gap-1.5">Show <select className={field} value={size} onChange={(e) => { setSize(Number(e.target.value)); setPage(0); }}>{SIZES.map((n) => <option key={n} value={n}>{n === 0 ? "All" : n}</option>)}</select> entries</label>
        <span className="text-[#667085] dark:text-[#9AA3B2]">Showing {t.rows.length ? (size === 0 ? 1 : page * size + 1) : 0} to {size === 0 ? t.rows.length : Math.min(t.rows.length, page * size + size)} of {t.rows.length} stocks</span>
      </div>
      <div className="overflow-x-auto">
        <table aria-label="Common stock holdings" className="w-full border-collapse border border-[#5783AD] text-[13px]">
          <thead><tr className="border-b-[3px] border-[#DEE2E6] align-bottom"><th className={hd}>Company Name</th>{o.funds.map((f) => <th key={f.code} className={hd}>{f.name} Holdings (%)</th>)}</tr></thead>
          <tbody>
            {shown.map((r, i) => (
              <tr key={`${r.scheme}-${i}`} className="border-b border-dotted border-black dark:border-white/50">
                <td className="px-3 py-3">{r.scheme}</td>
                {o.funds.map((f) => <td key={f.code} className="px-3 py-3 tabular-nums">{num(r[f.code] as number)}</td>)}
              </tr>
            ))}
            {!shown.length && <tr><td colSpan={o.funds.length + 1} className="px-3 py-6 text-center text-[#667085]">No stock is held by two or more of these funds.</td></tr>}
          </tbody>
        </table>
      </div>
      <div className="flex items-center justify-end gap-2 text-[12.5px]">
        <button type="button" className={btn} disabled={page === 0} onClick={() => setPage(page - 1)}>Previous</button><span>{page + 1} / {pages}</span>
        <button type="button" className={btn} disabled={page + 1 >= pages} onClick={() => setPage(page + 1)}>Next</button>
      </div>
      <p className="text-[12px] text-[#667085] dark:text-[#9AA3B2]">Portfolio holdings as on {o.as_of.length ? o.as_of.join(", ") : "-"}. {t.note}</p>
    </div>
  );
}

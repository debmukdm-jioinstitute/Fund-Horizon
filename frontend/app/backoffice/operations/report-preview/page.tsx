"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import { PREVIEW_KEY, call } from "@/components/operations/ClientReport";
import ExplainViewer from "@/components/operations/ExplainViewer";
import type { Ctx } from "@/lib/report-methods";

// Keys match SECTION_KEYS in backend/app/report/client_report.py; the PDF prints the ticked ones in the order shown here.
const SECTIONS: [string, string][] = [
  ["kpi", "Headline KPI banner"],
  ["summary", "PMS summary and Mutual fund summary, each separate (totals, XIRR, data gaps)"],
  ["pms", "PMS accounts (provider, contribution, withdrawal, value as on)"],
  ["holdings", "1. Folio & holding-wise valuation table"],
  ["fy", "Financial-year summary (value, new investments, XIRR, allocation)"],
  ["charts", "1B. Visual analytics & graphs"],
  ["alloc", "2. Asset-class & category allocation"],
  ["heatmap", "2B. Category-wise flows & valuation heatmap"],
  ["cashflow", "2C/2D. Period cash-flow & monthly inflow trend"],
  ["benchmark", "3. Nifty index benchmark comparison"],
  ["risk", "4. Quality, risk, capture & drawdown matrix"],
  ["stress", "5. Stress test & portfolio observations"],
  ["transactions", "Transaction report (dated transactions per folio)"],
  ["factsheets", "Factsheet & strategy highlights"],
  ["notes", "Notes & regulatory disclosures"],
  ["annex", "Transaction annexure: attached source statements"],
];
const LABEL = Object.fromEntries(SECTIONS);
const fyOf = (iso: string) => { const y = +iso.slice(0, 4) - (+iso.slice(5, 7) < 4 ? 1 : 0); return `${y}-${String((y + 1) % 100).padStart(2, "0")}`; };

type Fmt = { margins: { left: number; right: number; top: number; bottom: number }; font_scale: number; indent_mm: number; hide_empty: boolean; hidden: string[]; edits: [string, string][] };
const FMT0: Fmt = { margins: { left: 10, right: 10, top: 10, bottom: 13 }, font_scale: 1, indent_mm: 0, hide_empty: false, hidden: [], edits: [] };
const MARGIN_LABEL = { left: "Left", right: "Right", top: "Top", bottom: "Bottom" } as const;

type Rep = { client: { name?: string; date?: string }; attach_statements?: boolean } & Record<string, unknown>;

export default function ReportPreview() {
  const [report, setReport] = useState<Rep | null | undefined>(undefined); // undefined = still reading storage
  const [order, setOrder] = useState<string[]>(SECTIONS.map(([k]) => k));
  const [picked, setPicked] = useState<Set<string>>(new Set(SECTIONS.map(([k]) => k).filter((k) => k !== "transactions"))); // the transaction report is long: opt-in
  const [mfSplit, setMfSplit] = useState(false); // Portfolio Summary: mutual funds listed per uploaded file
  // Distinct uploaded files holding mutual funds, labelled by the account holder; a repeated holder gets the file name appended.
  const mfFiles = useMemo(() => {
    const rows = ((report?.rows ?? []) as { source_file?: string; asset_class?: string }[]).filter((r) => r.asset_class !== "PMS" && r.asset_class !== "Direct Equity");
    const files = Array.from(new Set(rows.map((r) => r.source_file || "")));
    const holder = (f: string) => ((report?.source_files ?? []) as { name: string; holder?: string }[]).find((s) => s.name === f)?.holder || "";
    return files.map((f) => ({ file: f, label: holder(f) && files.filter((g) => holder(g) === holder(f)).length === 1 ? holder(f) : holder(f) ? `${holder(f)} (${f})` : f }));
  }, [report]);
  const [mfLabels, setMfLabels] = useState<Record<string, string>>({}); // file name -> label the user typed
  const [page, setPage] = useState(1);
  const [zoom, setZoom] = useState("100"); // pdf viewer zoom: percent, or "page-fit"
  const [pages, setPages] = useState<number | null>(null);
  const [spans, setSpans] = useState<Record<string, { t: string; k: string[]; p: [number, number] }>>({}); // printed sections and their pages, read from the PDF
  const [gone, setGone] = useState<{ id: string; t: string; k: string[] }[]>([]); // sections crossed out, kept here so Undo can bring them back
  const [menu, setMenu] = useState<"" | "sections" | "preview">("");
  const [layoutOpen, setLayoutOpen] = useState(true);
  const frame = useRef<HTMLIFrameElement>(null);
  const [years, setYears] = useState<Set<string> | null>(null); // FYs shown in the transaction report; null = all
  const [drag, setDrag] = useState<string | null>(null);
  const [url, setUrl] = useState<string | null>(null);
  const [pdf, setPdf] = useState<Blob | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const blobUrl = useRef<string | null>(null);
  const [explainOn, setExplainOn] = useState(false); // hover-to-explain viewer instead of the browser PDF viewer
  const [fmt, setFmt] = useState<Fmt>(FMT0);
  const [past, setPast] = useState<Fmt[]>([]); // undo stack of layout / removed lines / text edits
  const lastEdit = useRef({ key: "", at: 0 });
  // key: typing in one field is one undo step (edits made within 1.5 s of each other in the same field are merged)
  const change = (fn: (f: Fmt) => Fmt, key = "") => {
    const now = Date.now(), same = key && lastEdit.current.key === key && now - lastEdit.current.at < 1500;
    lastEdit.current = { key, at: now };
    if (!same) setPast((p) => [...p.slice(-49), fmt]);
    setFmt(fn(fmt));
  };
  const undo = () => { const prev = past[past.length - 1]; if (!prev) return; setPast(past.slice(0, -1)); setFmt(prev); };

  useEffect(() => {
    let r: Rep | null = null;
    try { r = JSON.parse(localStorage.getItem(PREVIEW_KEY) || "null"); } catch { /* corrupt or blocked */ }
    setReport(r);
    if (r?.attach_statements === false) setPicked((p) => { const n = new Set(p); n.delete("annex"); return n; });
  }, []);

  const allYears = useMemo(() => {
    const rows = (report?.rows ?? []) as { flows?: [string, number][] }[];
    return Array.from(new Set(rows.flatMap((r) => (r.flows ?? []).map(([d]) => String(d)).filter((d) => /^\d{4}-\d{2}-\d{2}/.test(d)).map(fyOf)))).sort();
  }, [report]);
  // FY lines with no data at all in every table ("-" everywhere): offered for removal
  const emptyFys = useMemo(() => {
    const ys = ((report?.matrices as { fy?: { years?: { fy: string; value: unknown; new: unknown; xirr: Record<string, unknown>; alloc: unknown }[] } } | undefined)?.fy?.years) ?? [];
    return ys.filter((y) => y.value == null && y.new == null && !y.alloc && Object.values(y.xirr ?? {}).every((v) => v == null)).map((y) => y.fy);
  }, [report]);
  const chosen = useMemo(() => order.filter((k) => picked.has(k)), [order, picked]);
  const move = (k: string, to: number) => setOrder((o) => { const n = o.filter((x) => x !== k); n.splice(Math.max(0, Math.min(to, n.length)), 0, k); return n; });

  // Rebuild the PDF 120 ms after the last tick; a newer tick aborts the in-flight build.
  useEffect(() => {
    if (!report || !picked.size) return;
    const ctl = new AbortController();
    const t = setTimeout(async () => {
      setBusy(true); setErr(null);
      try {
        const blob = await call<Blob>("/pdf", {
          method: "POST", headers: { "Content-Type": "application/json" }, signal: ctl.signal,
          body: JSON.stringify({ ...report, sections: chosen, attach_statements: picked.has("annex"), mf_split: mfSplit, mf_labels: Object.fromEntries(mfFiles.map((f) => [f.file, (mfLabels[f.file]?.trim() || f.label).trim()]).filter(([, v]) => v)), txn_years: years && years.size < allYears.length ? Array.from(years) : null,
            layout: { margins_mm: fmt.margins, font_scale: fmt.font_scale, indent_mm: fmt.indent_mm, hide_empty: fmt.hide_empty, hidden_rows: fmt.hidden, edits: Object.fromEntries(fmt.edits.filter(([a]) => a.trim())) } }),
        }, true);
        if (ctl.signal.aborted) return;
        if (blobUrl.current) URL.revokeObjectURL(blobUrl.current);
        blobUrl.current = URL.createObjectURL(blob);
        setUrl(blobUrl.current);
        setPdf(blob);
      } catch (e) {
        if (!ctl.signal.aborted) setErr(e instanceof Error ? e.message : "Could not build the PDF.");
      } finally { if (!ctl.signal.aborted) setBusy(false); }
    }, 300);
    return () => { clearTimeout(t); ctl.abort(); };
  }, [report, picked, chosen, years, allYears.length, fmt, mfSplit, mfLabels, mfFiles]);

  useEffect(() => () => { if (blobUrl.current) URL.revokeObjectURL(blobUrl.current); }, []);

  const fileName = useMemo(() => `Portfolio Valuation Report - ${report?.client?.name || "Client"} - ${report?.client?.date || "Report"}.pdf`, [report]);
  const toggleYear = (y: string) => setYears((p) => { const n = new Set(p ?? allYears); if (n.has(y)) n.delete(y); else n.add(y); return n; });
  const toggle = (k: string) => setPicked((p) => { const n = new Set(p); if (n.has(k)) n.delete(k); else n.add(k); return n; });
  const ZOOMS = ["50", "75", "100", "125", "150", "page-fit"];
  const zoomLabel = (z: string) => (z === "page-fit" ? "Fit page" : `${z}%`);
  const stepZoom = (d: number) => setZoom((z) => ZOOMS[Math.max(0, Math.min(ZOOMS.length - 2, (z === "page-fit" ? 2 : ZOOMS.indexOf(z)) + d))]);
  const drop = (id: string, t: string, k: string[]) => { setGone((g) => [...g.filter((x) => x.id !== id), { id, t, k }]); setPicked((p) => { const n = new Set(p); k.forEach((x) => n.delete(x)); return n; }); };
  const restore = (id: string, k: string[]) => { setGone((g) => g.filter((x) => x.id !== id)); setPicked((p) => { const n = new Set(p); k.forEach((x) => n.add(x)); return n; }); };
  const goPage = (n: number) => setPage(Math.max(1, Math.min(pages ?? 1, n || 1)));
  const print = () => { try { frame.current?.contentWindow?.print(); } catch { if (url) window.open(url, "_blank"); } };
  // page count of the built PDF (the browser viewer does not expose it)
  useEffect(() => {
    if (!pdf) return;
    let dead = false;
    (async () => {
      try {
        const pdfjs = await import("pdfjs-dist");
        pdfjs.GlobalWorkerOptions.workerSrc = "/pdf.worker.min.mjs";
        const d = await pdfjs.getDocument({ data: new Uint8Array(await pdf.arrayBuffer()) }).promise;
        let sp = {};
        try { sp = JSON.parse(String(((await d.getMetadata()).info as { Keywords?: string }).Keywords || "{}")); } catch { /* no section map */ }
        if (!dead) { setPages(d.numPages); setSpans(sp); setPage((p) => Math.min(p, d.numPages)); }
        void d.destroy();
      } catch { if (!dead) setPages(null); }
    })();
    return () => { dead = true; };
  }, [pdf]);

  const ink = "text-[#16294F] dark:text-[#E6EDF7]", mute = "text-[#6B7686] dark:text-[#9AA3B2]", line = "border-[#D8E0EA] dark:border-[#2B3644]", link = "text-[#0B6FD1] dark:text-[#6CB4FF]";
  const panel = `flex flex-col rounded-lg border ${line} bg-white dark:bg-[#171E2A]`;
  const btn = `inline-flex h-9 items-center justify-center gap-1.5 rounded-lg border ${line} bg-white dark:bg-[#171E2A] px-3 text-[13px] font-semibold ${link} hover:bg-[#F3F7FC] dark:hover:bg-[#1E2735] disabled:opacity-40`;
  const btnPrimary = "inline-flex h-9 items-center justify-center gap-1.5 rounded-lg bg-[#0B6FD1] px-4 text-[13px] font-semibold text-white hover:bg-[#095CB0] disabled:opacity-40";
  const field = `h-8 w-full rounded-lg border ${line} bg-white dark:bg-[#0F151F] px-2.5 text-[14px] ${ink}`;
  const label = `mb-1.5 block text-[13px] ${mute}`;
  const eyebrow = `text-[11px] font-semibold uppercase tracking-[0.06em] ${mute}`;
  const box = "h-4 w-4 shrink-0 rounded-[3px] accent-[#0B6FD1]";
  const num = (v: string, lo: number, hi: number) => Math.min(hi, Math.max(lo, Number(v) || 0));
  const ico = (d: string) => <svg aria-hidden width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"><path d={d} /></svg>;
  const status = busy ? { t: "Updating preview…", c: "bg-[#D99100]" } : err ? { t: "Preview failed", c: "bg-[#B42318]" } : { t: "Preview ready", c: "bg-[#1E8A4C]" };
  const pageCount = pages ?? "…";

  if (report === undefined) return <p className="text-[13px]">Loading…</p>;
  if (report === null) return (
    <p className="text-[13px]">No report to preview. Go back to Operations → Client report, build the report, then click “Download Consolidated PDF”.</p>
  );
  const dis = !url || busy || !picked.size;
  const kebab = (which: "sections" | "preview", items: [string, () => void][]) => (
    <div className="relative">
      <button type="button" aria-label="More actions" aria-expanded={menu === which} onClick={() => setMenu(menu === which ? "" : which)} className={`flex h-8 w-8 items-center justify-center rounded-md hover:bg-[#F3F7FC] dark:hover:bg-[#1E2735] ${ink}`}>⋮</button>
      {menu === which && (
        <div role="menu" className={`absolute right-0 top-9 z-20 min-w-[180px] rounded-md border ${line} bg-white dark:bg-[#171E2A] py-1 shadow-lg`}>
          {items.map(([t, fn]) => <button key={t} type="button" role="menuitem" className={`block w-full px-3 py-2 text-left text-[13px] hover:bg-[#F3F7FC] dark:hover:bg-[#1E2735] ${ink}`} onClick={() => { setMenu(""); fn(); }}>{t}</button>)}
        </div>
      )}
    </div>
  );

  return (
    <div className="-mx-1 flex flex-col gap-4" onKeyDown={(e) => e.key === "Escape" && setMenu("")}>
      <nav aria-label="Breadcrumb" className={`text-[12px] ${mute}`}>Operations <span className="px-1">/</span> Portfolio reports <span className="px-1">/</span> PDF preview</nav>

      <header className="flex flex-wrap items-start justify-between gap-x-6 gap-y-3">
        <div className="flex items-start gap-3">
          <span aria-hidden className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-[#E6F0FB] dark:bg-[#1B2A3F] text-[#0B6FD1]">{ico("M4 1.5h5.5L13 5v9.5H4zM9 1.5V5h4M6 8.5h5M6 11h5")}</span>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
              <h1 className={`text-[22px] font-bold leading-7 ${ink}`}>Portfolio valuation report</h1>
              <span className="rounded-full bg-[#E3F4E8] dark:bg-[#12301F] px-2.5 py-0.5 text-[11px] font-semibold text-[#1E7A3A] dark:text-[#6FD79A]">Preview</span>
            </div>
            <p className={`mt-0.5 text-[14px] ${ink}`}><span className="font-semibold">{report.client?.name || "Client"}</span> <span className={`px-1.5 ${mute}`}>•</span><span className={mute}>Consolidated &amp; folio wise</span></p>
            <p className={`mt-1 flex flex-wrap gap-x-6 text-[12px] ${mute}`}>
              <span>Valuation date <span className={ink}>{report.client?.date || "-"}</span></span>
              {(report.client as { inception?: string } | undefined)?.inception ? <span>Inception <span className={ink}>{(report.client as { inception?: string }).inception}</span></span> : null}
            </p>
          </div>
        </div>
        <div className="flex flex-col items-start gap-2 sm:items-end">
          <div className="flex flex-wrap items-center gap-2">
            <button type="button" className={btn} disabled={!past.length} onClick={undo}>{ico("M5 3 2 6l3 3M2 6h7a4 4 0 0 1 0 8H6")} Undo</button>
            <a className={`${btn} ${dis ? "pointer-events-none opacity-40" : ""}`} href={url ?? undefined} target="_blank" rel="noreferrer" aria-disabled={dis}>Open full PDF {ico("M6 3H3v10h10v-3M9 3h4v4M13 3 7 9")}</a>
            <a className={`${btnPrimary} ${dis ? "pointer-events-none opacity-40" : ""}`} href={url ?? undefined} download={fileName} aria-disabled={dis}>{ico("M8 2v8M4.5 7 8 10.5 11.5 7M3 13.5h10")} Download PDF</a>
          </div>
          <p className={`flex gap-x-8 text-[12px] ${mute}`} role="status"><span>{chosen.length} of {SECTIONS.length} sections included</span><span>{pageCount} pages</span></p>
        </div>
      </header>

      <div className="grid gap-4 lg:grid-cols-[320px_minmax(0,1fr)_280px]">
        {/* Report sections */}
        <section className={panel} aria-label="Report sections">
          <div className={`border-b ${line} px-4 pb-3 pt-4`}>
            <div className="flex items-center justify-between gap-2">
              <h2 className={`text-[16px] font-bold ${ink}`}>Report sections</h2>
              <span className="rounded-full bg-[#E6F0FB] dark:bg-[#1B2A3F] px-2.5 py-1 text-[12px] font-semibold tabular-nums text-[#0B6FD1] dark:text-[#6CB4FF]">{chosen.length} / {SECTIONS.length}</span>
            </div>
            <p className={`mt-1 text-[13px] ${mute}`}>Choose what appears in the PDF.</p>
          </div>
          <div className="px-4 pt-3">
            <div className="flex items-center justify-between">
              <div className="flex gap-5 text-[14px] font-semibold">
                <button type="button" className={link} onClick={() => setPicked(new Set(SECTIONS.map(([k]) => k)))}>Select all</button>
                <button type="button" className={link} onClick={() => setPicked(new Set())}>Clear</button>
              </div>
              {kebab("sections", [["Reset section order", () => setOrder(SECTIONS.map(([k]) => k))], ["Back to the default selection", () => { setOrder(SECTIONS.map(([k]) => k)); setPicked(new Set(SECTIONS.map(([k]) => k).filter((k) => k !== "transactions"))); }]])}
            </div>
            <p className={`mb-2 mt-2 text-[12px] ${mute}`}>Drag to reorder sections</p>
          </div>
          <ul className="flex flex-col gap-0.5 px-2 pb-3">
            {order.map((k, i) => {
              const on = picked.has(k);
              return (
                <li key={k} draggable tabIndex={0} aria-label={`${LABEL[k]}, position ${i + 1} of ${order.length}. Arrow up or down moves it.`}
                  onDragStart={() => setDrag(k)} onDragEnd={() => setDrag(null)} onDragOver={(e) => e.preventDefault()}
                  onDrop={(e) => { e.preventDefault(); if (drag && drag !== k) move(drag, i); setDrag(null); }}
                  onKeyDown={(e) => { if (e.target !== e.currentTarget) return; if (e.key === "ArrowUp") { e.preventDefault(); move(k, i - 1); } else if (e.key === "ArrowDown") { e.preventDefault(); move(k, i + 1); } }}
                  className={`flex min-h-[38px] items-center gap-2.5 rounded px-2 py-1 outline-none focus-visible:ring-2 focus-visible:ring-[#0B6FD1] ${on ? "bg-[#EEF5FE] dark:bg-[#1B2A3F]" : ""} ${drag === k ? "opacity-40" : ""}`}>
                  <span aria-hidden className="cursor-grab select-none text-[13px] leading-none tracking-[-2px] text-[#A3AEBD]">⋮⋮</span>
                  <label className={`flex flex-1 cursor-pointer items-center gap-2.5 text-[13px] leading-[15px] ${on ? `${ink} font-medium` : mute}`}>
                    <input type="checkbox" className={box} checked={on} onChange={() => toggle(k)} /> <span>{LABEL[k]}</span>
                  </label>
                </li>
              );
            })}
          </ul>
          <div className={`mt-auto border-t ${line} px-4 py-3`}>
            <label className={`flex cursor-pointer items-start gap-2.5 text-[13px] leading-[18px] ${ink}`}>
              <input type="checkbox" className={`${box} mt-0.5`} checked={mfSplit} disabled={!picked.has("summary")} onChange={(e) => setMfSplit(e.target.checked)} />
              <span>Show mutual funds separately for each uploaded file (plus the overall total)</span>
            </label>
            {picked.has("summary") && mfSplit && mfFiles.length > 1 && (
              <div className="mt-3 space-y-2">
                <p className={`text-[12px] ${mute}`}>Name on each line. Pre-filled with the account holder read from the statement; edit if wrong.</p>
                {mfFiles.map((f) => (
                  <input key={f.file} type="text" maxLength={120} aria-label={`Summary name for ${f.file}`} placeholder={f.label} title={f.file}
                    value={mfLabels[f.file] ?? f.label} onChange={(e) => setMfLabels({ ...mfLabels, [f.file]: e.target.value })} className={field} />
                ))}
              </div>
            )}
            {picked.has("transactions") && allYears.length > 0 && (
              <div className={`mt-3 border-t ${line} pt-3`}>
                <p className={`mb-2 text-[13px] font-semibold ${ink}`}>Years in the transaction report</p>
                <div className="mb-2 flex gap-2">
                  <button type="button" className={btn} onClick={() => setYears(null)}>All years</button>
                  <button type="button" className={btn} onClick={() => setYears(new Set())}>None</button>
                </div>
                <div className="flex flex-wrap gap-x-3 gap-y-1.5">
                  {allYears.map((y) => (
                    <label key={y} className={`flex cursor-pointer items-center gap-1.5 text-[12px] ${ink}`}>
                      <input type="checkbox" className={box} checked={years === null || years.has(y)} onChange={() => toggleYear(y)} /> {y}
                    </label>
                  ))}
                </div>
                <p className={`mt-1.5 text-[12px] ${mute}`}>Totals outside the chosen years are stated under each folio, not hidden.</p>
              </div>
            )}
            <p className={`mt-3 text-[12px] ${mute}`}>Reorder with drag or use ↑ / ↓ keys.</p>
          </div>
        </section>

        {/* Document preview */}
        <section className={`${panel} min-w-0`} aria-label="Document preview">
          <div className="flex flex-wrap items-baseline gap-x-6 gap-y-1 px-4 pb-3 pt-4">
            <h2 className={`text-[16px] font-bold ${ink}`}>Document preview</h2>
            <p className={`text-[13px] ${mute}`}>Portfolio valuation · Consolidated &amp; folio wise</p>
          </div>
          <div className={`flex flex-wrap items-center gap-x-5 gap-y-2 border-y ${line} bg-[#FAFCFE] dark:bg-[#131A25] px-4 py-2`}>
            <label className={`flex cursor-pointer items-center gap-3 text-[13px] ${ink}`}>
              Explain on hover
              <button type="button" role="switch" aria-checked={explainOn} aria-label="Explain on hover" onClick={() => setExplainOn((v) => !v)} className={`relative h-5 w-9 rounded-full transition-colors ${explainOn ? "bg-[#0B6FD1]" : "bg-[#C5CEDA] dark:bg-[#3A4656]"}`}>
                <span className={`absolute top-0.5 h-4 w-4 rounded-full bg-white transition-all ${explainOn ? "left-[18px]" : "left-0.5"}`} />
              </button>
            </label>
            <div className={`flex items-center gap-2 ${explainOn ? "pointer-events-none opacity-40" : ""}`} aria-disabled={explainOn}>
              <button type="button" aria-label="Previous page" className={`h-8 w-8 rounded-md text-[18px] hover:bg-[#EEF3F9] dark:hover:bg-[#1E2735] disabled:opacity-30 ${ink}`} disabled={page <= 1} onClick={() => goPage(page - 1)}>‹</button>
              <input aria-label="Page number" inputMode="numeric" className={`h-8 w-11 rounded-md border ${line} bg-white dark:bg-[#0F151F] text-center text-[13px] tabular-nums ${ink}`} value={page} onChange={(e) => goPage(Number(e.target.value.replace(/\D/g, "")))} />
              <span className={`text-[13px] tabular-nums ${mute}`}>/ {pageCount}</span>
              <button type="button" aria-label="Next page" className={`h-8 w-8 rounded-md text-[18px] hover:bg-[#EEF3F9] dark:hover:bg-[#1E2735] disabled:opacity-30 ${ink}`} disabled={pages !== null && page >= pages} onClick={() => goPage(page + 1)}>›</button>
            </div>
            <div className={`flex items-center gap-1 ${explainOn ? "pointer-events-none opacity-40" : ""}`}>
              <button type="button" aria-label="Zoom out" className={`h-8 w-8 rounded-md text-[16px] hover:bg-[#EEF3F9] dark:hover:bg-[#1E2735] ${ink}`} onClick={() => stepZoom(-1)}>−</button>
              <select aria-label="Zoom" value={zoom} onChange={(e) => setZoom(e.target.value)} className={`h-8 rounded-md bg-transparent px-1 text-[13px] ${ink}`}>{ZOOMS.map((z) => <option key={z} value={z}>{zoomLabel(z)}</option>)}</select>
              <button type="button" aria-label="Zoom in" className={`h-8 w-8 rounded-md text-[16px] hover:bg-[#EEF3F9] dark:hover:bg-[#1E2735] ${ink}`} onClick={() => stepZoom(1)}>+</button>
              <button type="button" aria-label="Fit page" className={`h-8 w-8 rounded-md hover:bg-[#EEF3F9] dark:hover:bg-[#1E2735] ${ink} ${zoom === "page-fit" ? "bg-[#E6F0FB] dark:bg-[#1B2A3F]" : ""}`} onClick={() => setZoom("page-fit")}>{ico("M2 6V2h4M10 2h4v4M14 10v4h-4M6 14H2v-4")}</button>
            </div>
            <div className="ml-auto flex items-center gap-1">
              <button type="button" aria-label="Print" disabled={dis || explainOn} className={`flex h-8 w-8 items-center justify-center rounded-md hover:bg-[#EEF3F9] dark:hover:bg-[#1E2735] disabled:opacity-30 ${ink}`} onClick={print}>{ico("M4 6V2h8v4M4 11H2.5V6h11v5H12M4 9h8v5H4z")}</button>
              {kebab("preview", [["Open in a new tab", () => url && window.open(url, "_blank")], ["Download PDF", () => { if (!url) return; const a = document.createElement("a"); a.href = url; a.download = fileName; a.click(); }]])}
            </div>
          </div>
          {(Object.keys(spans).length > 0 || gone.length > 0) && (
            <ul aria-label="Sections in the PDF" className={`flex flex-wrap gap-2 border-b ${line} px-4 py-2`}>
              {Object.entries(spans).map(([id, s]) => (
                <li key={id} className={`flex items-center overflow-hidden rounded-full border text-[13px] ${page >= s.p[0] && page <= s.p[1] ? "border-[#0B6FD1] bg-[#E6F0FB] dark:bg-[#1B2A3F]" : line} ${ink}`}>
                  <button type="button" className="flex min-h-8 items-center gap-1.5 pl-3 pr-2" onClick={() => goPage(s.p[0])} title="Print this section (default). Go to its first page.">
                    <span aria-hidden className="font-bold text-[#1A7F4B]">✓</span>{s.t}<span className={`tabular-nums ${mute}`}>p.{s.p[0]}{s.p[1] > s.p[0] ? `–${s.p[1]}` : ""}</span>
                  </button>
                  <button type="button" aria-label={`Do not print ${s.t}`} title="Do not print this section" className="min-h-8 min-w-8 px-2 font-bold text-[#B42318] hover:bg-[#FDECEB] dark:hover:bg-[#3A1F1F]" onClick={() => drop(id, s.t, s.k)}>✗</button>
                </li>
              ))}
              {gone.map((g) => (
                <li key={g.id} className={`flex items-center overflow-hidden rounded-full border border-dashed text-[13px] ${line} ${mute}`}>
                  <span className="flex min-h-8 items-center gap-1.5 pl-3 pr-2"><span aria-hidden className="font-bold text-[#B42318]">✗</span><s>{g.t}</s></span>
                  <button type="button" className={`min-h-8 px-3 font-medium ${link}`} onClick={() => restore(g.id, g.k)}>Undo</button>
                </li>
              ))}
            </ul>
          )}
          <div className="min-h-[60vh] bg-[#E7ECF3] dark:bg-[#0F151F] p-3 sm:p-6">
            {err && <p role="alert" className="mb-3 rounded-lg bg-[#FDECEB] px-3 py-2 text-[13px] text-[#B42318]">{err}</p>}
            {!picked.size ? <p className={`text-[13px] ${ink}`}>Tick at least one section.</p> : url ? (
              explainOn ? pdf && <ExplainViewer blob={pdf} id={url} ctx={{ fy: (report.matrices as { fy?: Ctx["fy"] } | undefined)?.fy, rows: report.rows as Ctx["rows"] }} />
                : <iframe ref={frame} key={`${url}-${page}-${zoom}`} title="Consolidated PDF preview" src={`${url}#page=${page}&zoom=${zoom}&navpanes=0`} className="h-[78vh] w-full rounded border border-[#D8E0EA] dark:border-[#2B3644] bg-white shadow-sm" />
            ) : <p className={`text-[13px] ${ink}`}>Building preview…</p>}
          </div>
          <div className={`flex flex-wrap items-center justify-between gap-x-6 gap-y-1 rounded-b-lg bg-[#E7ECF3] dark:bg-[#0F151F] px-4 pb-3 text-[13px] ${mute}`}>
            <span>Page {page} of {pageCount} <span className="px-2">Landscape · 297 × 210 mm</span></span>
            {url && <a className={`inline-flex items-center gap-1.5 ${link}`} href={url} target="_blank" rel="noreferrer">ⓘ Not seeing every page? Open full PDF {ico("M6 3H3v10h10v-3M9 3h4v4M13 3 7 9")}</a>}
          </div>
        </section>

        {/* Report settings */}
        <section className={panel} aria-label="Report settings">
          <div className={`border-b ${line} px-4 pb-3 pt-4`}>
            <h2 className={`text-[16px] font-bold ${ink}`}>Report settings</h2>
            <p className={`mt-1 text-[13px] ${mute}`}>Formatting and report text</p>
          </div>
          <div className={`border-b ${line} px-4 py-4`}>
            <button type="button" aria-expanded={layoutOpen} onClick={() => setLayoutOpen((v) => !v)} className="flex w-full items-center justify-between">
              <span className={eyebrow}>Page layout</span><span aria-hidden className={`text-[12px] ${mute}`}>{layoutOpen ? "⌃" : "⌄"}</span>
            </button>
            {layoutOpen && (
              <div className="mt-3">
                <div className="mb-2 flex items-baseline justify-between"><span className={`text-[14px] font-medium ${ink}`}>Page margins</span><span className={`text-[12px] ${mute}`}>mm</span></div>
                <div className="grid grid-cols-2 gap-x-4 gap-y-3.5">
                  {(["left", "right", "top", "bottom"] as (keyof Fmt["margins"])[]).map((k) => (
                    <label key={k} className={label.replace("mb-1.5 block", "block")}>{MARGIN_LABEL[k]}
                      <input type="number" min={5} max={30} className={`${field} mt-1.5`} value={fmt.margins[k]} onChange={(e) => change((f) => ({ ...f, margins: { ...f.margins, [k]: num(e.target.value, 5, 30) } }), `m${k}`)} />
                    </label>
                  ))}
                  <label className={label.replace("mb-1.5 block", "block")}>Text size
                    <select className={`${field} mt-1.5`} value={fmt.font_scale} onChange={(e) => change((f) => ({ ...f, font_scale: Number(e.target.value) }))}>
                      {[0.9, 1, 1.1, 1.2].map((v) => <option key={v} value={v}>{Math.round(v * 100)}%</option>)}
                    </select>
                  </label>
                  <label className={label.replace("mb-1.5 block", "block")}>Heading indent
                    <span className="relative mt-1.5 block">
                      <input type="number" min={0} max={20} className={`${field} pr-9`} value={fmt.indent_mm} onChange={(e) => change((f) => ({ ...f, indent_mm: num(e.target.value, 0, 20) }), "indent")} />
                      <span aria-hidden className={`pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2 text-[13px] ${mute}`}>mm</span>
                    </span>
                  </label>
                </div>
                <button type="button" className={`mt-4 inline-flex items-center gap-2 text-[14px] font-semibold ${link}`} onClick={() => change(() => FMT0)}>{ico("M5 3 2 6l3 3M2 6h7a4 4 0 0 1 0 8H6")} Reset layout and edits</button>
              </div>
            )}
          </div>
          <div className={`border-b ${line} px-4 py-4`}>
            <p className={eyebrow}>Empty lines</p>
            <label className={`mt-3 flex cursor-pointer items-center gap-2.5 text-[14px] ${ink}`}>
              <input type="checkbox" className={box} checked={fmt.hide_empty} onChange={(e) => change((f) => ({ ...f, hide_empty: e.target.checked }))} /> Remove lines with no data
            </label>
            {emptyFys.length ? (
              <>
                <p className={`mb-2 mt-3 text-[13px] ${mute}`}>Or remove them one by one. Faded lines will not print. Click ↺ to bring one back.</p>
                <div className="flex flex-wrap gap-1.5">
                  {emptyFys.map((y) => { const off = fmt.hidden.includes(y) || fmt.hide_empty; return (
                    <span key={y} className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[12px] ${off ? "border-dashed border-[#B42318] text-[#B42318]" : `${line} ${ink}`}`}>
                      <span className={off ? "line-through opacity-50 blur-[1px]" : ""}>{y}</span>
                      <button type="button" aria-label={off ? `Restore ${y}` : `Remove ${y}`} disabled={fmt.hide_empty}
                        onClick={() => change((f) => ({ ...f, hidden: f.hidden.includes(y) ? f.hidden.filter((x) => x !== y) : [...f.hidden, y] }))} className="font-bold disabled:opacity-40">{off ? "↺" : "✕"}</button>
                    </span>); })}
                </div>
              </>
            ) : <p className={`mt-3 text-[13px] leading-[18px] ${mute}`}>No empty financial-year lines in this report.</p>}
          </div>
          <div className="px-4 py-4">
            <p className={eyebrow}>Edit report text</p>
            <label className={`mt-3 block text-[13px] ${mute}`}>Client name
              <input className={`${field} mt-1.5`} value={report.client?.name ?? ""} onChange={(e) => setReport({ ...report, client: { ...report.client, name: e.target.value } })} />
            </label>
            <p className={`mb-3 mt-3 text-[13px] leading-[18px] ${mute}`}>Replace wording everywhere it appears in the report.</p>
            {fmt.edits.map(([a, b], i) => (
              <div key={i} className="mb-2 flex items-center gap-1.5">
                <input aria-label="Text to find" placeholder="Printed text" className={field} value={a} onChange={(e) => change((f) => ({ ...f, edits: f.edits.map((x, j) => (j === i ? [e.target.value, x[1]] : x)) }), `ef${i}`)} />
                <input aria-label="Replace with" placeholder="New text" className={field} value={b} onChange={(e) => change((f) => ({ ...f, edits: f.edits.map((x, j) => (j === i ? [x[0], e.target.value] : x)) }), `er${i}`)} />
                <button type="button" aria-label="Remove this edit" className={`px-1 font-bold ${ink}`} onClick={() => change((f) => ({ ...f, edits: f.edits.filter((_, j) => j !== i) }))}>✕</button>
              </div>
            ))}
            <button type="button" className={`${btn} w-full`} onClick={() => change((f) => ({ ...f, edits: [...f.edits, ["", ""]] }))}>+ Add an edit</button>
            <div className="mt-4 rounded-lg bg-[#F0F4FA] dark:bg-[#1B2433] p-4">
              <p className={`text-[14px] font-bold ${ink}`}>Need context?</p>
              <p className={`mt-1.5 text-[13px] leading-[18px] ${mute}`}>Turn on Explain on hover to understand any box in the report.</p>
            </div>
          </div>
        </section>
      </div>

      <footer className={`flex flex-wrap items-center justify-between gap-x-6 gap-y-1 rounded-lg border ${line} bg-white dark:bg-[#171E2A] px-4 py-3 text-[13px] ${mute}`}>
        <span className="flex flex-wrap items-center gap-x-4 gap-y-1">
          <span className={`flex items-center gap-2 font-semibold ${ink}`}><span aria-hidden className={`h-2 w-2 rounded-full ${status.c}`} />{status.t}</span>
          <span>{chosen.length} sections included <span className="px-1">·</span> {pageCount} pages <span className="px-1">·</span> A4 landscape</span>
        </span>
        <span className="hidden md:inline">Drag sections to reorder. Changes are reflected in the report preview.</span>
        <span>Fund Horizon <span className="px-1">/</span> Operations</span>
      </footer>
    </div>
  );
}

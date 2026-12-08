"use client";

import React, { useState } from "react";
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, LabelList, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const RISKS = ["Conservative", "Moderately Conservative", "Moderate", "Moderately Aggressive", "Aggressive"];
const PERIODS = ["1 Year", "3 Years", "5 Years", "10 Years"];

export interface Kpi { label: string; value: number | string; fmt: "inr" | "pct" | "yrs" | "text"; main?: boolean }
export interface Board {
  period: string; note: string; young: string[];
  rows: { rank: number; name: string; about: string; rate: string; line: string; rupees: string; badge: string; width: number }[];
}
export interface Report {
  schemes: { head: string[]; rows: string[][]; total: string[] };
  history: { title: string; head: string[]; rows: string[][]; board_title: string; board: Board[] }[];
  cashflow: { title: string; head: string[]; rows: string[][] };
  topup: { title: string; subtitle: string; head: string[]; rows: string[][]; chart: { name: string; invested: number; growth: number }[] } | null;
  curve_labels: string[];
  glance: {
    kpis: { label: string; value: string; badge: string; main: boolean }[];
    bars: { title: string; labels: string[]; rows: { name: string; a: number; b: number; total: number; label: string }[] };
    schedule: { head: string[]; rows: string[][] };
    risk: [string, string][];
    risk_note: string;
    table: { head: string[]; rows: string[][] };
  };
}
interface Props {
  title: string; report: Report; kpis: Kpi[]; client: string; risk: string; purpose: string;
  curve: { year: number; invested: number; value: number }[]; schemes: { name: string; alloc_pct: number }[]; category: { name: string; pct: number }[];
}

const rs = (v: number) => `₹${v.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;
const short = (v: number) => (v >= 1e7 ? `₹${(v / 1e7).toFixed(1)} Cr` : v >= 1e5 ? `₹${(v / 1e5).toFixed(1)} L` : rs(v));

function Box({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="min-w-0 overflow-hidden rounded border border-[#5783AD]">
      <h3 className="bg-[#F2F2F2] px-3 py-2 text-[13.5px] font-bold text-[#415D8D] dark:bg-[#1B2433] dark:text-[#9DB4E0]">{title}</h3>
      {children}
    </section>
  );
}

const kpiText = (k: Kpi) => (k.fmt === "inr" ? rs(k.value as number) : k.fmt === "pct" ? `${k.value}%` : k.fmt === "yrs" ? `${k.value} Years` : String(k.value));

function Grid({ head, rows, left = 1, tall, compact }: { head: string[]; rows: React.ReactNode[][]; left?: number; tall?: boolean; compact?: boolean }) {
  return (
    <div className={`overflow-auto ${tall ? "max-h-[420px]" : ""}`}>
      <table className="w-full border-collapse text-[12.5px] tabular-nums">
        <thead className="sticky top-0 bg-white dark:bg-[#171E2A]"><tr className="border-b border-black text-[#415D8D] dark:border-[#9AA3B2] dark:text-[#9DB4E0]">{head.map((h, i) => <th key={i} className={`whitespace-nowrap px-2 py-1.5 ${i < left ? "text-left" : "text-right"}`}>{h}</th>)}</tr></thead>
        <tbody>{rows.map((r, i) => <tr key={i} className="border-b border-dotted border-[#999]">{r.map((c, j) => <td key={j} className={`px-2 py-1.5 ${j < left ? `text-left ${tall || compact ? "" : "min-w-[170px]"}` : "whitespace-nowrap text-right"}`}>{c}</td>)}</tr>)}</tbody>
      </table>
    </div>
  );
}

const SHADES = ["#1E40AF", "#38BDF8", "#0D9488", "#93C5FD", "#172554", "#0284C7", "#5EEAD4", "#64748B", "#7DD3FC"];

function Card({ title, aside, children }: { title: string; aside?: string; children: React.ReactNode }) {
  return (
    <article className="min-w-0 border border-b-2 border-[#CBDCF7] border-b-[#93C5FD] bg-white p-3 shadow-[0_8px_18px_-8px_rgba(30,64,175,0.25)] dark:border-[#2C3A55] dark:border-b-[#3B5B99] dark:bg-[#171E2A]">
      <div className="mb-2 flex items-baseline justify-between gap-2 border-b border-[#DBEAFE] pb-1.5 dark:border-[#2C3A55]">
        <h4 className="text-[13px] font-semibold">{title}</h4>
        {aside && <span className="shrink-0 text-[11px] text-[#64748B] dark:text-[#9AA3B2]">{aside}</span>}
      </div>
      {children}
    </article>
  );
}

// A bar with a side and a top face, as in the printed report.
function DepthBar({ x = 0, y = 0, width = 0, height = 0, fill, side, cap }: { x?: number; y?: number; width?: number; height?: number; fill?: string; side: string; cap?: boolean }) {
  if (height <= 0) return <g />;
  const r = x + width;
  return (
    <g>
      <rect x={x} y={y} width={width} height={height} fill={fill} />
      <polygon points={`${r},${y} ${r + 6},${y - 4} ${r + 6},${y + height - 4} ${r},${y + height}`} fill={side} />
      {cap && <polygon points={`${x},${y} ${x + 6},${y - 4} ${r + 6},${y - 4} ${r},${y}`} fill="#7DD3FC" />}
    </g>
  );
}

function Allocation({ title, aside, rows }: { title: string; aside: string; rows: { name: string; pct: number }[] }) {
  const sorted = [...rows].sort((a, b) => b.pct - a.pct);
  return (
    <Card title={title} aside={aside}>
      <div className="flex flex-col items-center gap-3 sm:flex-row">
        <div className="h-32 w-32 shrink-0">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie data={sorted} dataKey="pct" nameKey="name" innerRadius="62%" outerRadius="96%" startAngle={90} endAngle={-270}>{sorted.map((r, i) => <Cell key={r.name} fill={SHADES[i % SHADES.length]} />)}</Pie>
              <Tooltip formatter={(v) => `${Number(v).toFixed(1)}%`} />
            </PieChart>
          </ResponsiveContainer>
        </div>
        <ul className="w-full min-w-0 flex-1 space-y-1.5">
          {sorted.map((r, i) => (
            <li key={r.name}>
              <div className="flex items-center gap-2 text-[12px]">
                <span className="h-2 w-2 shrink-0" style={{ background: SHADES[i % SHADES.length] }} />
                <span className="min-w-0 flex-1 truncate" title={r.name}>{r.name}</span>
                <b className="tabular-nums">{r.pct.toFixed(1)}%</b>
              </div>
              <div className="mt-0.5 h-[3px] bg-[#E2E8F0] dark:bg-[#2C3A55]"><div className="h-full" style={{ width: `${r.pct}%`, background: SHADES[i % SHADES.length] }} /></div>
            </li>
          ))}
        </ul>
      </div>
    </Card>
  );
}

function Glance({ report, curve, schemes, category }: Pick<Props, "report" | "curve" | "schemes" | "category">) {
  const g = report.glance;
  const [valueLabel, investedLabel] = report.curve_labels;
  return (
    <section aria-label="Your plan at a glance" className="space-y-3 border border-t-[3px] border-[#BFDBFE] border-t-[#1E40AF] bg-gradient-to-br from-white to-[#F3F8FF] p-3 dark:border-[#2C3A55] dark:border-t-[#3B5B99] dark:from-[#171E2A] dark:to-[#141B27]">
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <h3 className="text-lg font-bold">Your Plan at a Glance</h3>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
          {g.kpis.map((k) => (
            <div key={k.label} className={`border border-b-2 px-3 py-1.5 ${k.main ? "border-[#93C5FD] border-b-[#2563EB] bg-[#E0EEFF] dark:bg-[#1D2C4A]" : "border-[#BFDBFE] border-b-[#93C5FD] bg-white dark:border-[#2C3A55] dark:bg-[#171E2A]"}`}>
              <div className="text-[10.5px] font-semibold uppercase text-[#64748B] dark:text-[#9AA3B2]">{k.label}</div>
              <div className={`text-[17px] font-bold tabular-nums ${k.main ? "text-[#1E40AF] dark:text-[#93C5FD]" : ""}`}>{k.value} {k.badge && <span className="text-[11px] font-semibold text-[#1D4ED8] dark:text-[#7DD3FC]">{k.badge}</span>}</div>
            </div>
          ))}
        </div>
      </div>

      <div className="grid gap-3 lg:grid-cols-2">
        <Card title="Projected Growth">
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={curve} margin={{ top: 8, right: 8 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="year" fontSize={11} unit=" yr" />
                <YAxis tickFormatter={short} fontSize={11} width={62} />
                <Tooltip formatter={(v) => rs(Number(v))} labelFormatter={(l) => `Year ${l}`} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Area dataKey="value" name={valueLabel} stroke="#1D4ED8" strokeWidth={2} fill="#38BDF8" fillOpacity={0.25} dot={{ r: 2.5 }} />
                <Area dataKey="invested" name={investedLabel} stroke="#64748B" strokeDasharray="4 3" fill="none" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card title={g.bars.title}>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={g.bars.rows} margin={{ top: 16, right: 8 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="name" fontSize={11} />
                <YAxis tickFormatter={short} fontSize={11} width={62} />
                <Tooltip formatter={(v) => rs(Number(v))} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="a" name={g.bars.labels[0]} stackId="s" fill="#1E40AF" maxBarSize={44} shape={<DepthBar side="#172554" />} />
                <Bar dataKey="b" name={g.bars.labels[1]} stackId="s" fill="#38BDF8" maxBarSize={44} shape={<DepthBar side="#0284C7" cap />}>
                  <LabelList dataKey="label" position="top" offset={8} fontSize={11} />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Allocation title="Fund Allocation" aside={`${schemes.length} schemes`} rows={schemes.map((s) => ({ name: s.name, pct: s.alloc_pct }))} />
        <Allocation title="Category Split" aside={`${category.length} categories`} rows={category} />
        <Card title="Year-by-Year Projection (₹)"><Grid head={g.schedule.head} rows={g.schedule.rows} left={1} compact /></Card>
        <Card title="Portfolio Risk and Return" aside="3 Years">
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
            {g.risk.map(([k, v]) => (
              <div key={k} className="border border-b-2 border-[#DBEAFE] border-b-[#BFDBFE] bg-[#F8FBFF] px-2 py-1.5 dark:border-[#2C3A55] dark:bg-[#1B2433]">
                <div className="text-[10.5px] font-medium uppercase text-[#64748B] dark:text-[#9AA3B2]">{k}</div>
                <div className="text-[14px] font-bold tabular-nums">{v}</div>
              </div>
            ))}
          </div>
        </Card>
      </div>
      <Card title="Scheme-Level Analytics"><Grid head={g.table.head} rows={g.table.rows} left={2} /></Card>
      <p className="text-[11px] text-[#64748B] dark:text-[#9AA3B2]">Projections are illustrative and subject to market risks. {g.risk_note}</p>
    </section>
  );
}

// Schemes ranked by yearly growth, one period at a time.
function Growth({ title, board }: { title: string; board: Board[] }) {
  const [period, setPeriod] = useState(() => ([2, 1, 0, 3].map((k) => board[k]).find((b) => b.rows.length) ?? board[2]).period);
  const b = board.find((x) => x.period === period) ?? board[2];
  const best = b.rows[0];
  const muted = "text-[#64748B] dark:text-[#9AA3B2]";
  return (
    <section className="border border-t-[3px] border-[#BFDBFE] border-t-[#1E40AF] bg-gradient-to-br from-white to-[#F3F8FF] p-3 dark:border-[#2C3A55] dark:border-t-[#3B5B99] dark:from-[#171E2A] dark:to-[#141B27]">
      <div className="flex flex-col gap-2 border-b border-[#DBEAFE] pb-3 lg:flex-row lg:items-center lg:justify-between dark:border-[#2C3A55]">
        <div><h3 className="text-lg font-bold">{title}</h3><p className={`text-[12.5px] ${muted}`}>{b.note}</p></div>
        <div className="flex flex-wrap gap-2" role="group" aria-label="Period">
          {board.map((x) => <button key={x.period} type="button" aria-pressed={x.period === period} onClick={() => setPeriod(x.period)} className={`border border-b-2 px-3 py-1.5 text-[13px] font-semibold ${x.period === period ? "border-[#172554] bg-[#1E40AF] text-white" : "border-[#BFDBFE] border-b-[#93C5FD] bg-white dark:border-[#2C3A55] dark:bg-[#171E2A]"}`}>{x.period}</button>)}
        </div>
      </div>
      {!best ? <p className="py-4 text-[13px]">None of these schemes has {b.period.toLowerCase()} of history.</p> : (
        <>
          <div className="my-3 flex flex-col gap-2 border border-l-4 border-[#93C5FD] border-l-[#1E40AF] bg-[#E0EEFF] p-3 sm:flex-row sm:items-center sm:justify-between dark:bg-[#1D2C4A]">
            <div className="flex items-center gap-3">
              <span aria-hidden className="grid h-9 w-9 shrink-0 place-items-center bg-[#1E40AF] text-white">★</span>
              <div><div className="text-[14px] font-bold">Best in {b.period}: {best.name}</div><div className={`text-[12.5px] ${muted}`}>{best.line} about <b>{best.rupees.slice(1)}</b></div></div>
            </div>
            <div className="sm:text-right"><div className="text-[19px] font-bold text-[#1E40AF] dark:text-[#93C5FD]">↗ {best.rate}</div><div className={`text-[12px] ${muted}`}>Highest yearly growth</div></div>
          </div>
          <ol className="space-y-2">
            {b.rows.map((x) => (
              <li key={x.name} className={`grid grid-cols-[auto_1fr] items-center gap-x-3 gap-y-2 border border-b-2 bg-white p-3 md:grid-cols-[auto_1.2fr_1.3fr_150px] dark:bg-[#171E2A] ${x.rank === 1 ? "border-[#93C5FD] border-b-[#2563EB]" : "border-[#DBEAFE] border-b-[#BFDBFE] dark:border-[#2C3A55]"}`}>
                <span className={`grid h-8 w-8 place-items-center border border-[#BFDBFE] text-[13px] font-bold ${x.rank === 1 ? "bg-[#1E40AF] text-white" : "text-[#1E40AF] dark:text-[#93C5FD]"}`}>#{x.rank}</span>
                <div className="min-w-0"><div className="text-[13.5px] font-bold">{x.name}</div><div className={`text-[12px] ${muted}`}>{x.about}</div></div>
                <div className="col-span-2 min-w-0 md:col-span-1">
                  <div className="h-4 border border-[#BFDBFE] bg-[#E2ECFA] dark:border-[#2C3A55] dark:bg-[#1B2433]"><div className="h-full border-r-2 border-[#0F172A] bg-gradient-to-r from-[#3B82F6] to-[#1E40AF]" style={{ width: `${x.width}%` }} /></div>
                  <div className={`mt-1 text-[12px] ${muted}`}>{x.line} <b className="text-[#1D4ED8] dark:text-[#7DD3FC]">{x.rupees}</b></div>
                </div>
                <div className="col-span-2 flex items-center justify-between gap-2 md:col-span-1 md:flex-col md:items-end md:gap-1">
                  <span className="text-[15px] font-bold">{x.badge === "Fell" ? "↘" : "↗"} {x.rate}</span>
                  <span className={`border border-[#BFDBFE] px-2 py-0.5 text-[11px] font-semibold ${x.rank === 1 && x.badge !== "Fell" ? "bg-[#1E40AF] text-white" : "text-[#1D4ED8] dark:text-[#7DD3FC]"}`}>{x.badge}</span>
                </div>
              </li>
            ))}
          </ol>
        </>
      )}
      <p className={`mt-3 text-[12px] ${muted}`}><b>Tip:</b> Look at 5 Years or 10 Years to see steady long-term growth. Past growth does not guarantee future returns.{b.young.length > 0 && ` Not old enough for ${b.period}: ${b.young.join(", ")}.`}</p>
    </section>
  );
}

export default function ProposalReport({ title, report, kpis, client, risk, purpose, curve, schemes, category }: Props) {
  const level = RISKS.indexOf(risk);
  const stats = [{ label: "Investor Name", text: client, main: false }, ...kpis.map((k) => ({ label: k.label, text: kpiText(k), main: !!k.main }))];
  const { head, rows, total } = report.schemes;

  return (
    <div className="space-y-4">
      <h2 className="break-words text-lg text-[#345D94] dark:text-[#9DB4E0]">Investment Presentation - {title.replace(" Custom", "")} (Investment Purpose: {purpose})</h2>
      <Box title="Investment Presentation - Summary">
        <div className="grid grid-cols-2 gap-3 p-3 sm:grid-cols-4">
          {stats.map((s) => <div key={s.label}><div className="text-[12px] font-semibold text-[#415D8D] dark:text-[#9DB4E0]">{s.label}</div><div className={`break-words text-[15px] font-bold ${s.main ? "text-terminal-positive" : ""}`}>{s.text}</div></div>)}
          <div>
            <div className="text-[12px] font-semibold text-[#415D8D] dark:text-[#9DB4E0]">Risk Profile</div>
            {level < 0 ? <div className="text-[13px]">Not selected</div> : (
              <div role="img" aria-label={`Riskometer: ${risk}`}>
                <div className="mt-1 flex h-2.5">{["#9CC653", "#C5CF5B", "#E0B252", "#D69256", "#B85A55"].map((c, i) => <div key={c} className="relative flex-1" style={{ background: c }}>{i === level && <span className="absolute -top-2 left-1/2 -translate-x-1/2 text-[13px] leading-none text-[#16215C] dark:text-white">▼</span>}</div>)}</div>
                <div className="mt-1 text-[11.5px] font-bold">{risk}</div>
              </div>
            )}
          </div>
        </div>
      </Box>

      <Box title="Suggested Schemes">
        <Grid head={head} rows={[...rows, [<b key="t">Grand Total</b>, "", "", "", "", "", ...total.map((v, i) => <b key={i}>{v}</b>)]]} />
        <p className="px-3 py-2 text-[11.5px] text-[#667085] dark:text-[#9AA3B2]">Expected returns are the category assumptions (mean 10-year rolling returns, AMFI circular 135/BP/109/2023-24) unless changed by the adviser. They are not guaranteed.</p>
      </Box>

      {report.history.map((h) => (
        <Box key={h.title} title={h.title}>
          <Grid head={["Scheme Name", ...PERIODS.flatMap((p) => h.head.map((c) => `${p}: ${c}`))]} rows={h.rows} />
        </Box>
      ))}

      <Box title={report.cashflow.title}><Grid tall head={report.cashflow.head} rows={report.cashflow.rows} /></Box>

      {report.topup && (
        <Box title={`${report.topup.title} ${report.topup.subtitle}`}><Grid head={report.topup.head} rows={report.topup.rows} /></Box>
      )}

      <Glance report={report} curve={curve} schemes={schemes} category={category} />
      {report.history.map((h) => <Growth key={h.board_title} title={h.board_title} board={h.board} />)}
      <p className="text-[11.5px] text-[#667085] dark:text-[#9AA3B2]">Mutual fund investments are subject to market risks, read all scheme related documents carefully. Past performance may or may not be sustained. Historical returns use month-end NAV.</p>
    </div>
  );
}

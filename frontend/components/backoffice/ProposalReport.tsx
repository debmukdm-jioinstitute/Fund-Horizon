"use client";

import React from "react";
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const RISKS = ["Conservative", "Moderately Conservative", "Moderate", "Moderately Aggressive", "Aggressive"];
const COLOURS = ["#183883", "#5BB031", "#13A89E", "#F2A541", "#8E5572", "#6C8EAD", "#C0657A", "#3D5A80", "#98C1D9"];
const PERIODS = ["1 Year", "3 Years", "5 Years", "10 Years"];

export interface Kpi { label: string; value: number | string; fmt: "inr" | "pct" | "yrs" | "text"; main?: boolean }
export interface Report {
  schemes: { head: string[]; rows: string[][]; total: string[] };
  history: { title: string; head: string[]; rows: string[][]; chart_title: string; series: { name: string; values: (number | null)[] }[] }[];
  cashflow: { title: string; head: string[]; rows: string[][] };
  topup: { title: string; subtitle: string; head: string[]; rows: string[][]; chart: { name: string; invested: number; growth: number }[] } | null;
  curve_labels: string[];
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

function Grid({ head, rows, left = 1, tall }: { head: string[]; rows: React.ReactNode[][]; left?: number; tall?: boolean }) {
  return (
    <div className={`overflow-auto ${tall ? "max-h-[420px]" : ""}`}>
      <table className="w-full border-collapse text-[12.5px] tabular-nums">
        <thead className="sticky top-0 bg-white dark:bg-[#171E2A]"><tr className="border-b border-black text-[#415D8D] dark:border-[#9AA3B2] dark:text-[#9DB4E0]">{head.map((h, i) => <th key={i} className={`whitespace-nowrap px-2 py-1.5 ${i < left ? "text-left" : "text-right"}`}>{h}</th>)}</tr></thead>
        <tbody>{rows.map((r, i) => <tr key={i} className="border-b border-dotted border-[#999]">{r.map((c, j) => <td key={j} className={`px-2 py-1.5 ${j < left ? `text-left ${tall ? "" : "min-w-[170px]"}` : "whitespace-nowrap text-right"}`}>{c}</td>)}</tr>)}</tbody>
      </table>
    </div>
  );
}

const Chart = ({ title, children }: { title: string; children: React.ReactElement }) => (
  <Box title={title}><div className="h-72 p-2"><ResponsiveContainer width="100%" height="100%">{children}</ResponsiveContainer></div></Box>
);

const Donut = ({ title, rows }: { title: string; rows: { name: string; pct: number }[] }) => (
  <Chart title={title}>
    <PieChart>
      <Pie data={rows} dataKey="pct" nameKey="name" innerRadius="50%" outerRadius="75%">{rows.map((r, i) => <Cell key={r.name} fill={COLOURS[i % COLOURS.length]} />)}</Pie>
      <Tooltip formatter={(v) => `${Number(v).toFixed(1)}%`} />
      <Legend wrapperStyle={{ fontSize: 11 }} />
    </PieChart>
  </Chart>
);

export default function ProposalReport({ title, report, kpis, client, risk, purpose, curve, schemes, category }: Props) {
  const level = RISKS.indexOf(risk);
  const [valueLabel, investedLabel] = report.curve_labels;
  const stats = [{ label: "Investor Name", text: client, main: false }, ...kpis.map((k) => ({ label: k.label, text: kpiText(k), main: !!k.main }))];
  const { head, rows, total } = report.schemes;

  return (
    <div className="space-y-4">
      <h2 className="break-words text-lg text-[#345D94] dark:text-[#9DB4E0]">Investment Presentation - {title.replace(" Custom", "")} (Investment Purpose: {purpose})</h2>
      <Box title="Investment Presentation - Summary">
        <div className="grid grid-cols-2 gap-3 p-3 sm:grid-cols-4">
          {stats.map((s) => <div key={s.label}><div className="text-[12px] font-semibold text-[#415D8D] dark:text-[#9DB4E0]">{s.label}</div><div className={`break-words text-[15px] font-bold ${s.main ? "text-[#4C9A2A]" : ""}`}>{s.text}</div></div>)}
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

      <div className="grid gap-4 lg:grid-cols-2">
        <Chart title={`${investedLabel} and ${valueLabel.toLowerCase()}`}>
          <AreaChart data={curve}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="year" fontSize={11} unit=" yr" />
            <YAxis tickFormatter={short} fontSize={11} width={70} />
            <Tooltip formatter={(v) => rs(Number(v))} labelFormatter={(l) => `Year ${l}`} />
            <Legend wrapperStyle={{ fontSize: 11 }} />
            <Area dataKey="value" name={valueLabel} stroke="#183883" fill="#5BB031" fillOpacity={0.3} />
            <Area dataKey="invested" name={investedLabel} stroke="#8D99AE" fill="#8D99AE" fillOpacity={0.35} />
          </AreaChart>
        </Chart>
        {report.topup && (
          <Chart title="Future value with annual top-up">
            <BarChart data={report.topup.chart}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" fontSize={11} />
              <YAxis tickFormatter={short} fontSize={11} width={70} />
              <Tooltip formatter={(v) => rs(Number(v))} />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              <Bar dataKey="invested" name="Invested" stackId="a" fill="#183883" />
              <Bar dataKey="growth" name="Growth" stackId="a" fill="#5BB031" />
            </BarChart>
          </Chart>
        )}
        <Donut title="Scheme allocation" rows={schemes.map((s) => ({ name: s.name, pct: s.alloc_pct }))} />
        <Donut title="Category allocation" rows={category} />
      </div>
      {report.history.map((h) => (
        <Chart key={h.chart_title} title={h.chart_title}>
          <BarChart data={PERIODS.map((period, p) => ({ period, ...Object.fromEntries(h.series.map((s) => [s.name, s.values[p]])) }))}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="period" fontSize={11} />
            <YAxis fontSize={11} width={40} />
            <Tooltip />
            <Legend wrapperStyle={{ fontSize: 11 }} />
            {h.series.map((s, i) => <Bar key={s.name} dataKey={s.name} fill={COLOURS[i % COLOURS.length]} />)}
          </BarChart>
        </Chart>
      ))}
      <p className="text-[11.5px] text-[#667085] dark:text-[#9AA3B2]">Mutual fund investments are subject to market risks, read all scheme related documents carefully. Past performance may or may not be sustained. Historical returns use month-end NAV.</p>
    </div>
  );
}

"use client";

import React from "react";
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const RISKS = ["Conservative", "Moderately Conservative", "Moderate", "Moderately Aggressive", "Aggressive"];
const COLOURS = ["#183883", "#5BB031", "#13A89E", "#F2A541", "#8E5572", "#6C8EAD", "#C0657A", "#3D5A80", "#98C1D9"];
const PERIODS = [["1", "1 Year"], ["3", "3 Years"], ["5", "5 Years"], ["10", "10 Years"]] as const;

type History = { invested: number; value: number; xirr: number | null } | null;
export interface SipData {
  schemes: { code: string; name: string; category: string; inception: string; riskometer: string; exp_ret: number; sip: number; invested: number; fv: number }[];
  history: ({ code: string; name: string } & Record<"1" | "3" | "5" | "10", History>)[];
  cashflow: { month: number; start: number; sip: number; gain: number; end: number }[];
  topup: { pct: number; initial: number; invested: number; growth: number; fv: number; extra: number | null; extra_pct: number | null }[];
}
interface Props { data: SipData; client: string; risk: string; purpose: string; sip: number; years: number; expectedReturn: number; invested: number; futureValue: number; category: { name: string; pct: number }[] }

const n = (v: number) => v.toLocaleString("en-IN", { maximumFractionDigits: 0 });
const rs = (v: number) => `₹${n(v)}`;
const short = (v: number) => (v >= 1e7 ? `₹${(v / 1e7).toFixed(1)} Cr` : v >= 1e5 ? `₹${(v / 1e5).toFixed(1)} L` : rs(v));

function Box({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="min-w-0 overflow-hidden rounded border border-[#5783AD]">
      <h3 className="bg-[#F2F2F2] px-3 py-2 text-[13.5px] font-bold text-[#415D8D] dark:bg-[#1B2433] dark:text-[#9DB4E0]">{title}</h3>
      {children}
    </section>
  );
}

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

export default function SipReport({ data, client, risk, purpose, sip, years, expectedReturn, invested, futureValue, category }: Props) {
  const period = `${years} Years`;
  const level = RISKS.indexOf(risk);
  const stats: [string, string][] = [["Investor Name", client], ["SIP Amount", rs(sip)], ["SIP Period", period], ["Expected Return", `${expectedReturn}%`], ["Total Invested", rs(invested)], ["Total Growth", rs(futureValue - invested)], ["Total Future Value", rs(futureValue)]];
  const curve = data.cashflow.filter((c) => c.month % 12 === 0 || c.month === data.cashflow.length).map((c) => ({ year: +(c.month / 12).toFixed(1), Invested: c.month * c.sip, Value: c.end }));
  const xirr = PERIODS.map(([k, label]) => ({ period: label, ...Object.fromEntries(data.history.map((h) => [h.name, h[k]?.xirr ?? null])) }));

  return (
    <div className="space-y-4">
      <h2 className="text-lg text-[#345D94] dark:text-[#9DB4E0]">Investment Presentation - SIP (Investment Purpose: {purpose})</h2>
      <Box title="Investment Presentation - Summary">
        <div className="grid grid-cols-2 gap-3 p-3 sm:grid-cols-4">
          {stats.map(([label, value]) => <div key={label}><div className="text-[12px] font-semibold text-[#415D8D] dark:text-[#9DB4E0]">{label}</div><div className={`break-words text-[15px] font-bold ${label === "Total Future Value" ? "text-[#4C9A2A]" : ""}`}>{value}</div></div>)}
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

      <Box title="Suggested SIP Schemes">
        <Grid head={["Scheme", "Inception Date", "Category", "Risk-O-Meter", "Period", "SIP Expected Return (%)", "Monthly SIP Amount (Rs.)", "Total Invested (Rs.)", "Future Value"]}
          rows={[...data.schemes.map((s) => [s.name, s.inception, s.category, s.riskometer, period, `${s.exp_ret}%`, rs(s.sip), rs(s.invested), rs(s.fv)]),
            [<b key="t">Grand Total</b>, "", "", "", "", "", <b key="s">{rs(sip)}</b>, <b key="i">{rs(invested)}</b>, <b key="f">{rs(futureValue)}</b>]]} />
        <p className="px-3 py-2 text-[11.5px] text-[#667085] dark:text-[#9AA3B2]">Expected returns are the category assumptions (mean 10-year rolling returns, AMFI circular 135/BP/109/2023-24) unless changed by the adviser. They are not guaranteed.</p>
      </Box>

      <Box title="Growth of Rs. 10,000 Monthly SIP - (Historical Return)">
        <Grid head={["Scheme Name", ...PERIODS.flatMap(([, l]) => [`${l}: Total SIP Invested`, `${l}: Current Value`, `${l}: XIRR (%)`])]}
          rows={data.history.map((h) => [h.name, ...PERIODS.flatMap(([k]) => { const v = h[k]; return v ? [n(v.invested), n(v.value), v.xirr?.toFixed(2) ?? "-"] : ["-", "-", "-"]; })])} />
      </Box>

      <Box title="SIP Cash Flow">
        <Grid tall head={["Month", "Balance at Start", "SIP Amount", "Gain", "Balance at End"]} rows={data.cashflow.map((c) => [c.month, n(c.start), n(c.sip), n(c.gain), n(c.end)])} />
      </Box>

      <Box title={`SIP with Top-up - ${period} (What if you do the SIP with Annual Top up)`}>
        <Grid head={["Top-up", "Initial SIP Amount", "Total Amount Invested", "Total Growth", "Total Future Value", "Enhanced Growth Amount", "Enhanced Growth (%)"]}
          rows={data.topup.map((t) => [t.pct ? `SIP Amount With ${t.pct}% Annual Top-up` : "SIP Amount Without Top-up", n(t.initial), n(t.invested), n(t.growth), n(t.fv), t.extra == null ? "-" : <b key="e">{n(t.extra)}</b>, t.extra_pct == null ? "-" : <b key="p">{t.extra_pct.toFixed(2)}</b>])} />
      </Box>

      <div className="grid gap-4 lg:grid-cols-2">
        <Chart title="Amount invested and projected value">
          <AreaChart data={curve}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="year" fontSize={11} unit=" yr" />
            <YAxis tickFormatter={short} fontSize={11} width={70} />
            <Tooltip formatter={(v) => rs(Number(v))} labelFormatter={(l) => `Year ${l}`} />
            <Legend wrapperStyle={{ fontSize: 11 }} />
            <Area dataKey="Value" stroke="#183883" fill="#5BB031" fillOpacity={0.3} />
            <Area dataKey="Invested" stroke="#8D99AE" fill="#8D99AE" fillOpacity={0.35} />
          </AreaChart>
        </Chart>
        <Chart title="Future value with annual top-up">
          <BarChart data={data.topup.map((t) => ({ name: t.pct ? `${t.pct}% top-up` : "No top-up", Invested: t.invested, Growth: t.growth }))}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="name" fontSize={11} />
            <YAxis tickFormatter={short} fontSize={11} width={70} />
            <Tooltip formatter={(v) => rs(Number(v))} />
            <Legend wrapperStyle={{ fontSize: 11 }} />
            <Bar dataKey="Invested" stackId="a" fill="#183883" />
            <Bar dataKey="Growth" stackId="a" fill="#5BB031" />
          </BarChart>
        </Chart>
        <Donut title="Scheme allocation" rows={data.schemes.map((s) => ({ name: s.name, pct: (s.sip / sip) * 100 }))} />
        <Donut title="Category allocation" rows={category} />
      </div>
      <Chart title="Historical SIP return, XIRR (%)">
        <BarChart data={xirr}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="period" fontSize={11} />
          <YAxis fontSize={11} width={40} />
          <Tooltip />
          <Legend wrapperStyle={{ fontSize: 11 }} />
          {data.history.map((h, i) => <Bar key={h.code} dataKey={h.name} fill={COLOURS[i % COLOURS.length]} />)}
        </BarChart>
      </Chart>
      <p className="text-[11.5px] text-[#667085] dark:text-[#9AA3B2]">Mutual fund investments are subject to market risks, read all scheme related documents carefully. Past performance may or may not be sustained. SIP returns are shown in XIRR (%).</p>
    </div>
  );
}

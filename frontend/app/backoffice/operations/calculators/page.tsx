"use client";

import React, { useState } from "react";
import PerspectiveHome, { box, label } from "@/components/backoffice/PerspectiveHome";
import { CALCULATORS, CATEGORIES } from "@/lib/calculators";

export default function CalculatorsLanding() {
  const [cat, setCat] = useState("all");
  const list = CALCULATORS.filter((c) => cat === "all" || c.category === cat);
  const pick = (on: boolean) => `${box} ${on ? "!border-[#D4F55A] !text-[#D4F55A]" : ""}`;
  return (
    <PerspectiveHome
      badge="Calculators"
      newTab
      kicker="Operations / Calculators"
      title="Financial calculators"
      subtitle={`One toolkit. ${CALCULATORS.length} ways to plan a client's goal.`}
      meta={<a href="/backoffice/operations" className="bg-[#0E110D] px-5 py-3 text-[15px] text-white">← Operations</a>}
      rail={
        <>
          <div className={label}>Your toolkit</div>
          <div className="text-[64px] leading-none text-[#6B8A12]">{list.length}<span className="ml-3 text-[20px] text-[#9AA093]">tools</span></div>
          <div className={label}>Category</div>
          <button type="button" aria-pressed={cat === "all"} onClick={() => setCat("all")} className={pick(cat === "all")}>All categories</button>
          {CATEGORIES.filter((c) => CALCULATORS.some((x) => x.category === c)).map((c) => (
            <button key={c} type="button" aria-pressed={cat === c} onClick={() => setCat(c)} className={pick(cat === c)}>{c}</button>
          ))}
          <button type="button" onClick={() => setCat("all")} className="block w-full border-t border-[#D9DDD3] pt-6 text-center text-[16px] text-[#6B7064]">Reset filters</button>
        </>
      }
      views={list.map((c) => ({ key: c.id, title: c.title, text: c.blurb, tag: `${c.category} · Calculator`, href: `/backoffice/operations/calculators/${c.id}` }))}
    />
  );
}

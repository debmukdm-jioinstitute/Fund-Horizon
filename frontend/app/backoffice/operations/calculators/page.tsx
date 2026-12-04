"use client";

import React, { useState } from "react";
import PerspectiveHome, { box, label } from "@/components/backoffice/PerspectiveHome";
import { CALCULATORS, CATEGORIES } from "@/lib/calculators";

export default function CalculatorsLanding() {
  const [cat, setCat] = useState("all");
  const list = CALCULATORS.filter((c) => cat === "all" || c.category === cat);
  const pick = (on: boolean) => `${box} ${on ? "!border-terminal-accent !text-terminal-accent" : ""}`;
  return (
    <PerspectiveHome
      badge="Calculators"
      newTab
      kicker="Operations / Calculators"
      title="Financial calculators"
      subtitle={`One toolkit. ${CALCULATORS.length} ways to plan a client's goal.`}
      meta={<a href="/backoffice/operations" className="bg-terminal-accent px-5 py-3 text-[15px] text-terminal-bg">← Operations</a>}
      rail={
        <>
          <div className={label}>Your toolkit</div>
          <div className="text-[64px] leading-none text-terminal-accent">{list.length}<span className="ml-3 text-[20px] text-terminal-secondary">tools</span></div>
          <div className={label}>Category</div>
          <button type="button" aria-pressed={cat === "all"} onClick={() => setCat("all")} className={pick(cat === "all")}>All categories</button>
          {CATEGORIES.filter((c) => CALCULATORS.some((x) => x.category === c)).map((c) => (
            <button key={c} type="button" aria-pressed={cat === c} onClick={() => setCat(c)} className={pick(cat === c)}>{c}</button>
          ))}
          <button type="button" onClick={() => setCat("all")} className="block w-full border-t border-terminal-border pt-6 text-center text-[16px] text-terminal-secondary">Reset filters</button>
        </>
      }
      views={list.map((c) => ({ key: c.id, title: c.title, text: c.blurb, tag: `${c.category} · Calculator`, href: `/backoffice/operations/calculators/${c.id}` }))}
    />
  );
}

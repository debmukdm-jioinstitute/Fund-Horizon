"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AcademyProvider } from "@/components/academy/AcademyContext";
import { ProcessNote } from "@/components/academy/ProcessNote";
import {
  PROCESS_NOTE_META,
  PROCESS_NOTE_PHASES,
  type ProcessNotePhase,
  type ProcessNoteStep,
  type ProcessNoteTopic,
} from "./processNoteDtp";

// Tick marks on steps are kept on this device only, under a new key.
// The reused ProcessNote component keeps its own Day 1 to Day 5 ticks under
// fh_onboarding_days; this browser does not read or write that key.
const TICKS_KEY = "fh_process_note_ticks";

function loadTicks(): string[] {
  try {
    const raw = window.localStorage.getItem(TICKS_KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.filter((v): v is string => typeof v === "string") : [];
  } catch {
    return [];
  }
}

function countSteps(phase: ProcessNotePhase): number {
  return phase.topics.reduce((n, t) => n + t.steps.length, 0);
}

function countTicked(phase: ProcessNotePhase, ticks: ReadonlySet<string>): number {
  return phase.topics.reduce(
    (n, t) => n + t.steps.filter((s) => ticks.has(s.id)).length,
    0,
  );
}

function highlight(text: string, query: string): React.ReactNode {
  const q = query.trim();
  if (!q) return text;
  const lower = text.toLowerCase();
  const needle = q.toLowerCase();
  const parts: React.ReactNode[] = [];
  let start = 0;
  let at = lower.indexOf(needle, start);
  let key = 0;
  while (at !== -1) {
    if (at > start) parts.push(text.slice(start, at));
    parts.push(
      <mark key={key++} className="bg-terminal-accentBg text-terminal-accent">
        {text.slice(at, at + needle.length)}
      </mark>,
    );
    start = at + needle.length;
    at = lower.indexOf(needle, start);
  }
  if (start < text.length) parts.push(text.slice(start));
  return <>{parts}</>;
}

type SearchHit = { phase: ProcessNotePhase; topic: ProcessNoteTopic; step: ProcessNoteStep };

export function ProcessNoteBrowser() {
  const router = useRouter();
  const [ticks, setTicks] = useState<string[]>(() =>
    typeof window === "undefined" ? [] : loadTicks(),
  );
  const [openPhaseId, setOpenPhaseId] = useState("p1");
  const [openTopicId, setOpenTopicId] = useState("1.1");
  const [query, setQuery] = useState("");
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  useEffect(() => {
    try {
      window.localStorage.setItem(TICKS_KEY, JSON.stringify(ticks));
    } catch {
      // Ticks are a convenience; a full store must not break the page.
    }
  }, [ticks]);

  const tickSet = useMemo(() => new Set(ticks), [ticks]);
  const totalSteps = useMemo(
    () => PROCESS_NOTE_PHASES.reduce((n, p) => n + countSteps(p), 0),
    [],
  );
  const tickedTotal = ticks.length;
  const overallPct = totalSteps ? Math.round((tickedTotal / totalSteps) * 100) : 0;

  const toggleTick = useCallback((stepId: string) => {
    setTicks((prev) =>
      prev.includes(stepId) ? prev.filter((id) => id !== stepId) : [...prev, stepId],
    );
  }, []);

  const selectTopic = useCallback((phaseId: string, topicId: string) => {
    setOpenPhaseId(phaseId);
    setOpenTopicId(topicId);
    setMobileNavOpen(false);
  }, []);

  const academyGo = useCallback(() => {
    router.push("/backoffice/learn");
  }, [router]);

  const searchHits = useMemo<SearchHit[]>(() => {
    const q = query.trim().toLowerCase();
    if (!q) return [];
    const hits: SearchHit[] = [];
    for (const phase of PROCESS_NOTE_PHASES) {
      for (const topic of phase.topics) {
        for (const step of topic.steps) {
          if (
            `${phase.title} ${topic.number} ${topic.title} ${step.title} ${step.body}`
              .toLowerCase()
              .includes(q)
          ) {
            hits.push({ phase, topic, step });
          }
        }
      }
    }
    return hits;
  }, [query]);

  const visiblePhases = useMemo(() => {
    if (!query.trim()) return PROCESS_NOTE_PHASES;
    const hitPhaseIds = new Set(searchHits.map((h) => h.phase.id));
    return PROCESS_NOTE_PHASES.filter((p) => hitPhaseIds.has(p.id));
  }, [query, searchHits]);

  const openPhase =
    PROCESS_NOTE_PHASES.find((p) => p.id === openPhaseId) ?? PROCESS_NOTE_PHASES[0];
  const openTopic =
    openPhase.topics.find((t) => t.id === openTopicId) ?? openPhase.topics[0];
  const isProcessNoteTopic = openTopic.id === "8.2";
  const openPhaseTicked = countTicked(openPhase, tickSet);
  const openPhaseTotal = countSteps(openPhase);
  const searching = query.trim().length > 0;

  const bar = "h-full rounded-full bg-gradient-to-r from-[#4C9AFF] to-[#1A73E8] transition-[width] duration-700 ease-out";

  return (
    <div className="space-y-5">
      {/* Header: title, back link, overall progress, search, print */}
      <header className="terminal-panel space-y-4 p-4 sm:p-6">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <h1 className="text-[28px] font-medium leading-tight tracking-tight text-terminal-primary sm:text-[40px]">
              Process Note
            </h1>
            <p className="mt-1 text-[14px] text-terminal-secondary">
              {PROCESS_NOTE_META.title} (version {PROCESS_NOTE_META.version}, revised{" "}
              {PROCESS_NOTE_META.revision}). Tick each step as you finish it.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2 print:hidden">
            <Link href="/backoffice" className="terminal-btn">
              <span aria-hidden>←</span> Back to backoffice
            </Link>
            <button type="button" onClick={() => window.print()} className="terminal-btn-accent" title="Print the open topic">
              Print this topic
            </button>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-3" aria-label="Overall progress">
          <div className="h-3 min-w-[10rem] flex-1 overflow-hidden rounded-full bg-terminal-accentBg">
            <div className={bar} style={{ width: `${overallPct}%` }} />
          </div>
          <span className="shrink-0 text-[13px] text-terminal-secondary">
            <strong className="text-[20px] font-medium text-terminal-accent">{overallPct}%</strong>{" "}
            ({tickedTotal} of {totalSteps} steps done)
          </span>
        </div>
        <div role="search" className="flex items-center gap-3 bg-terminal-surface px-4 py-1.5 print:hidden">
          <span aria-hidden className="text-[18px] text-terminal-accent">⌕</span>
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search phases, topics and steps"
            aria-label="Search the Process Note"
            className="h-9 min-w-0 flex-1 bg-transparent text-[16px] text-terminal-primary placeholder:text-terminal-secondary"
          />
          {query && (
            <button type="button" onClick={() => setQuery("")} className="terminal-btn fh-pop">
              Clear
            </button>
          )}
        </div>
      </header>

      <button
        type="button"
        onClick={() => setMobileNavOpen((o) => !o)}
        aria-expanded={mobileNavOpen}
        className="terminal-btn-accent !h-auto min-h-[44px] w-full !justify-between !whitespace-normal py-2 text-left md:hidden print:hidden"
      >
        <span>
          Phase {openPhase.number}: {openPhase.title}
        </span>
        <span className="shrink-0">{mobileNavOpen ? "Hide ▲" : "All topics ▼"}</span>
      </button>

      <div className="flex flex-col gap-5 md:flex-row md:items-start">
        {/* Left: phases and topics */}
        <nav
          aria-label="Phases and topics"
          className={`${mobileNavOpen ? "fh-pop block" : "hidden"} w-full shrink-0 space-y-2 md:sticky md:top-20 md:block md:max-h-[calc(100vh-6rem)] md:w-72 md:overflow-y-auto md:pr-1 print:hidden`}
        >
          {visiblePhases.map((phase) => {
            const done = countTicked(phase, tickSet);
            const total = countSteps(phase);
            const pct = total ? Math.round((done / total) * 100) : 0;
            const open = phase.id === openPhaseId;
            return (
              <div key={phase.id} className="rounded-2xl border border-terminal-border bg-terminal-surface p-1.5">
                <button
                  type="button"
                  onClick={() => setOpenPhaseId(phase.id)}
                  aria-expanded={open}
                  className="flex w-full items-center gap-2.5 rounded-xl p-1.5 text-left"
                >
                  <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-[13px] font-medium ${open ? "bg-terminal-accent text-white dark:text-[#0B1626]" : "bg-terminal-accentBg text-terminal-accent"}`}>
                    {phase.number}
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block text-[13px] font-medium text-terminal-primary">
                      <span className="sr-only">Phase {phase.number}: </span>
                      {highlight(phase.title, query)}
                    </span>
                    <span className="mt-1 block h-1.5 overflow-hidden rounded-full bg-terminal-accentBg">
                      <span className={`block ${bar}`} style={{ width: `${pct}%` }} />
                    </span>
                  </span>
                  <span className="shrink-0 text-[11px] text-terminal-secondary">
                    {done}/{total}
                  </span>
                </button>
                {open && (
                  <ul className="fh-pop space-y-1 pt-1">
                    {phase.topics.map((topic) => {
                      const topicDone = topic.steps.filter((s) => tickSet.has(s.id)).length;
                      const current = topic.id === openTopic.id && !searching;
                      return (
                        <li key={topic.id}>
                          <button
                            type="button"
                            onClick={() => selectTopic(phase.id, topic.id)}
                            aria-current={current ? "page" : undefined}
                            className={`flex w-full items-center justify-between gap-2 rounded-xl px-3 py-2 text-left text-[13px] ${current ? "bg-terminal-accentBg font-medium text-terminal-accent" : "text-terminal-secondary hover:bg-terminal-accentBg hover:text-terminal-primary"}`}
                          >
                            <span>
                              {topic.number} {highlight(topic.title, query)}
                            </span>
                            <span className="shrink-0 text-[11px]">
                              {topicDone}/{topic.steps.length}
                            </span>
                          </button>
                        </li>
                      );
                    })}
                  </ul>
                )}
              </div>
            );
          })}
          {visiblePhases.length === 0 && (
            <p className="text-[13px] text-terminal-secondary">No phase, topic or step matches that search.</p>
          )}
        </nav>

        {/* Right: search results or the open topic */}
        <div className="min-w-0 flex-1">
          {searching ? (
            <section aria-label="Search results">
              <h2 className="text-[20px] font-medium text-terminal-primary">
                {searchHits.length} matching step{searchHits.length === 1 ? "" : "s"}
              </h2>
              <p className="text-[13px] text-terminal-secondary">Click a result to open its topic.</p>
              <ul className="mt-3 space-y-3">
                {searchHits.map((hit) => (
                  <li key={hit.step.id}>
                    <button
                      type="button"
                      onClick={() => {
                        setQuery("");
                        selectTopic(hit.phase.id, hit.topic.id);
                      }}
                      className="w-full rounded-2xl border border-terminal-border bg-terminal-surface p-4 text-left"
                    >
                      <span className="block text-[12px] text-terminal-accent">
                        Phase {hit.phase.number} {hit.phase.title} / {hit.topic.number} {hit.topic.title}
                      </span>
                      <span className="block text-[15px] font-medium text-terminal-primary">
                        {highlight(hit.step.title, query)}
                      </span>
                      <span className="block text-[13px] text-terminal-secondary">
                        {highlight(hit.step.body, query)}
                      </span>
                    </button>
                  </li>
                ))}
                {searchHits.length === 0 && (
                  <li className="text-[13px] text-terminal-secondary">No step matches that search. Try a shorter word.</li>
                )}
              </ul>
            </section>
          ) : (
            <section key={openTopic.id} aria-label="Open topic" className="space-y-3">
              <div className="terminal-panel p-4 sm:p-5">
                <p className="text-[12px] font-medium text-terminal-accent">
                  Phase {openPhase.number}: {openPhase.title} (Desktop Procedure page {openPhase.dtpPage})
                </p>
                <h2 className="mt-1 text-[22px] font-medium leading-tight text-terminal-primary sm:text-[26px]">
                  {openTopic.number} {openTopic.title}
                </h2>
                <p className="mt-1 text-[14px] text-terminal-secondary">{openPhase.intro}</p>
                <div className="mt-3 flex flex-wrap items-center gap-3">
                  {openPhase.href && (
                    <a href={openPhase.href} className="terminal-btn-accent print:hidden">
                      Open this part of the backoffice <span aria-hidden>↗</span>
                    </a>
                  )}
                  <span className="rounded-full bg-terminal-accentBg px-3 py-1 text-[12px] text-terminal-accent">
                    {openPhaseTicked} of {openPhaseTotal} steps done in this phase
                  </span>
                </div>
              </div>

              {isProcessNoteTopic ? (
                <div>
                  <p className="mb-3 text-[13px] text-terminal-secondary">
                    This is the live New Joiner Process Note from the Academy. The Desktop
                    Procedure lists only its shell (title, 10 sections, checklist, first
                    week), so the full note below comes from the Academy page itself.
                  </p>
                  <AcademyProvider go={academyGo}>
                    <ProcessNote />
                  </AcademyProvider>
                </div>
              ) : (
                <ol className="space-y-3">
                  {openTopic.steps.map((step, i) => {
                    const done = tickSet.has(step.id);
                    return (
                      <li key={step.id} className="fh-up" style={{ animationDelay: `${Math.min(i, 8) * 50}ms` }}>
                        <label className={`flex cursor-pointer items-start gap-3 rounded-2xl border border-terminal-border p-4 ${done ? "bg-terminal-accentBg" : "bg-terminal-surface"}`}>
                          <input
                            type="checkbox"
                            checked={done}
                            onChange={() => toggleTick(step.id)}
                            aria-label={`Mark step ${step.id} done`}
                            className="peer sr-only"
                          />
                          <span
                            aria-hidden
                            className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border-2 border-terminal-accent text-[14px] transition-all duration-300 peer-focus-visible:ring-4 peer-focus-visible:ring-[#4C9AFF] ${done ? "scale-110 bg-terminal-accent text-white dark:text-[#0B1626]" : "text-transparent"}`}
                          >
                            ✓
                          </span>
                          <span className="min-w-0">
                            <span className="block text-[15px] font-medium text-terminal-primary">{step.title}</span>
                            <span className="mt-0.5 block text-[14px] leading-relaxed text-terminal-secondary">{step.body}</span>
                            <span className="mt-1 block text-[11px] text-terminal-secondary">
                              Step {step.id}
                              {done ? " - done" : ""}
                            </span>
                          </span>
                        </label>
                      </li>
                    );
                  })}
                </ol>
              )}
            </section>
          )}
        </div>
      </div>
    </div>
  );
}

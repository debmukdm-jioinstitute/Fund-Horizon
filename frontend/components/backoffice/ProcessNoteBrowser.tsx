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

  return (
    <div className="space-y-4">
      {/* Header: title, back link, overall progress, search, print */}
      <div className="flex flex-col gap-3 border-b border-terminal-border pb-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h1 className="text-[20px] font-medium tracking-tight text-terminal-primary">
              Process Note
            </h1>
            <p className="text-[13px] text-terminal-secondary">
              {PROCESS_NOTE_META.title} (version {PROCESS_NOTE_META.version}, revised{" "}
              {PROCESS_NOTE_META.revision}). Tick each step as you finish it.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Link href="/backoffice" className="terminal-btn text-[12px] py-1 px-2.5">
              Back to backoffice
            </Link>
            <button
              type="button"
              onClick={() => window.print()}
              className="terminal-btn text-[12px] py-1 px-2.5"
              title="Print the open topic"
            >
              Print this topic
            </button>
          </div>
        </div>
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
          <label className="flex flex-1 items-center gap-2 border border-terminal-border bg-terminal-surface px-2.5 py-1.5">
            <span className="text-[13px] text-terminal-secondary">Search</span>
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search phases, topics and steps"
              aria-label="Search the Process Note"
              className="min-w-0 flex-1 bg-transparent text-[13px] text-terminal-primary outline-none placeholder:text-terminal-secondary"
            />
            {query && (
              <button
                type="button"
                onClick={() => setQuery("")}
                className="text-[12px] text-terminal-accent"
              >
                Clear
              </button>
            )}
          </label>
          <div className="flex min-w-0 flex-1 items-center gap-2" aria-label="Overall progress">
            <div className="h-2 min-w-0 flex-1 rounded bg-terminal-surface border border-terminal-border">
              <div
                className="h-full rounded bg-terminal-accent"
                style={{ width: `${overallPct}%` }}
              />
            </div>
            <span className="shrink-0 text-[12px] text-terminal-secondary">
              {tickedTotal} of {totalSteps} steps done ({overallPct}%)
            </span>
          </div>
        </div>
      </div>

      {/* Mobile: phase picker + topic list */}
      <div className="space-y-2 md:hidden">
        <button
          type="button"
          onClick={() => setMobileNavOpen((o) => !o)}
          aria-expanded={mobileNavOpen}
          className="terminal-btn w-full justify-between text-[13px] py-2 px-3"
        >
          <span>
            Phase {openPhase.number}: {openPhase.title}
          </span>
          <span aria-hidden>{mobileNavOpen ? "Hide" : "Show"}</span>
        </button>
        {mobileNavOpen && (
          <div className="space-y-1 border border-terminal-border bg-terminal-surface p-2">
            {visiblePhases.map((phase) => {
              const done = countTicked(phase, tickSet);
              const total = countSteps(phase);
              return (
                <button
                  key={phase.id}
                  type="button"
                  onClick={() => {
                    setOpenPhaseId(phase.id);
                    const first = phase.topics[0];
                    if (first) setOpenTopicId(first.id);
                  }}
                  aria-current={phase.id === openPhaseId ? "true" : undefined}
                  className="block w-full rounded border border-terminal-border bg-terminal-bg px-2 py-1.5 text-left text-[13px] text-terminal-primary"
                >
                  Phase {phase.number}: {highlight(phase.title, query)} ({done}/{total})
                </button>
              );
            })}
          </div>
        )}
      </div>

      <div className="flex gap-4">
        {/* Left: phases and topics */}
        <nav aria-label="Phases and topics" className="hidden w-72 shrink-0 md:block">
          <div className="space-y-1">
            {visiblePhases.map((phase) => {
              const done = countTicked(phase, tickSet);
              const total = countSteps(phase);
              const pct = total ? Math.round((done / total) * 100) : 0;
              const open = phase.id === openPhaseId;
              return (
                <div key={phase.id} className="border border-terminal-border bg-terminal-surface">
                  <button
                    type="button"
                    onClick={() => setOpenPhaseId(phase.id)}
                    aria-expanded={open}
                    className="flex w-full items-center justify-between gap-2 px-2 py-1.5 text-left"
                  >
                    <span className="text-[13px] font-medium text-terminal-primary">
                      Phase {phase.number}: {highlight(phase.title, query)}
                    </span>
                    <span className="shrink-0 text-[11px] text-terminal-secondary">
                      {done}/{total}
                    </span>
                  </button>
                  <div className="mx-2 h-1.5 rounded bg-terminal-bg border border-terminal-border">
                    <div
                      className="h-full rounded bg-terminal-accent"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                  {open && (
                    <ul className="space-y-px px-1 pb-1 pt-1">
                      {phase.topics.map((topic) => {
                        const topicDone = topic.steps.filter((s) =>
                          tickSet.has(s.id),
                        ).length;
                        return (
                          <li key={topic.id}>
                            <button
                              type="button"
                              onClick={() => selectTopic(phase.id, topic.id)}
                              aria-current={
                                topic.id === openTopicId && !searching ? "page" : undefined
                              }
                              className="flex w-full items-center justify-between gap-2 rounded px-2 py-1 text-left text-[13px] text-terminal-secondary hover:bg-terminal-accentBg hover:text-terminal-primary"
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
              <p className="text-[13px] text-terminal-secondary">
                No phase, topic or step matches that search.
              </p>
            )}
          </div>
        </nav>

        {/* Right: search results or the open topic */}
        <div className="min-w-0 flex-1">
          {searching ? (
            <section aria-label="Search results">
              <h2 className="text-[16px] font-medium text-terminal-primary">
                {searchHits.length} matching step{searchHits.length === 1 ? "" : "s"}
              </h2>
              <p className="text-[13px] text-terminal-secondary">
                Click a result to open its topic.
              </p>
              <ul className="mt-3 space-y-2">
                {searchHits.map((hit) => (
                  <li
                    key={hit.step.id}
                    className="border border-terminal-border bg-terminal-surface p-3"
                  >
                    <button
                      type="button"
                      onClick={() => selectTopic(hit.phase.id, hit.topic.id)}
                      className="text-left"
                    >
                      <span className="block text-[12px] text-terminal-secondary">
                        Phase {hit.phase.number} {hit.phase.title} / {hit.topic.number}{" "}
                        {hit.topic.title}
                      </span>
                      <span className="block text-[14px] font-medium text-terminal-primary">
                        {highlight(hit.step.title, query)}
                      </span>
                      <span className="block text-[13px] text-terminal-secondary">
                        {highlight(hit.step.body, query)}
                      </span>
                    </button>
                  </li>
                ))}
                {searchHits.length === 0 && (
                  <li className="text-[13px] text-terminal-secondary">
                    No step matches that search. Try a shorter word.
                  </li>
                )}
              </ul>
            </section>
          ) : (
            <section aria-label="Open topic">
              <div className="border-b border-terminal-border pb-2">
                <p className="text-[12px] text-terminal-secondary">
                  Phase {openPhase.number}: {openPhase.title} (Desktop Procedure page{" "}
                  {openPhase.dtpPage})
                </p>
                <h2 className="text-[18px] font-medium text-terminal-primary">
                  {openTopic.number} {openTopic.title}
                </h2>
                <p className="text-[13px] text-terminal-secondary">{openPhase.intro}</p>
                {openPhase.href && (
                  <a
                    href={openPhase.href}
                    className="text-[13px] text-terminal-accent underline"
                  >
                    Open this part of the backoffice
                  </a>
                )}
                <p className="mt-1 text-[12px] text-terminal-secondary">
                  {openPhaseTicked} of {openPhaseTotal} steps done in this phase.
                </p>
              </div>

              {isProcessNoteTopic ? (
                <div className="pt-3">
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
                <ol className="mt-3 space-y-2">
                  {openTopic.steps.map((step) => {
                    const done = tickSet.has(step.id);
                    return (
                      <li
                        key={step.id}
                        className="border border-terminal-border bg-terminal-surface p-3"
                      >
                        <label className="flex cursor-pointer items-start gap-2">
                          <input
                            type="checkbox"
                            checked={done}
                            onChange={() => toggleTick(step.id)}
                            aria-label={`Mark step ${step.id} done`}
                            className="mt-0.5 h-4 w-4 shrink-0 accent-[#1A73E8]"
                          />
                          <span>
                            <span className="block text-[14px] font-medium text-terminal-primary">
                              {step.title}
                            </span>
                            <span className="block text-[13px] leading-relaxed text-terminal-secondary">
                              {step.body}
                            </span>
                            <span className="block text-[11px] text-terminal-secondary">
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

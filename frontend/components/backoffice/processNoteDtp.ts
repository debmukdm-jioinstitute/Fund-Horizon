// Fund Horizon Process Note - web data draft.
// Source: "Fund Horizon - Backoffice - Desktop Procedure" (DTP), 237 pages,
// created by Debabrata Mukherjee, last revision 7 December 2026, Version 1.0.
// Every step below comes from the DTP text. Figures are quoted only where the
// DTP gives them. No market content (no Nifty hero, index tiles, Breadth,
// Flows, Biggest moves, Sectors today) and no password or credential appears.
// Simple English only; every label is explained on first use.

export type ProcessNoteStep = { id: string; title: string; body: string };
export type ProcessNoteTopic = { id: string; number: string; title: string; steps: ProcessNoteStep[] };
export type ProcessNotePhase = { id: string; number: number; title: string; dtpPage: number; href?: string; intro: string; topics: ProcessNoteTopic[] };

export const PROCESS_NOTE_META = {
  title: "Fund Horizon - Backoffice - Desktop Procedure",
  source: "Fund Horizon - Backoffice - Desktop Procedure (DTP), 237 pages",
  revision: "7 December 2026",
  version: "1.0",
};


import { PROCESS_NOTE_PHASES_A } from "./processNoteDtpA";
import { PROCESS_NOTE_PHASE_4_FIRST } from "./processNoteDtpB";
import { PROCESS_NOTE_PHASE_4_REST_TOPICS, PROCESS_NOTE_PHASE_5 } from "./processNoteDtpB2";
import { PROCESS_NOTE_PHASES_C } from "./processNoteDtpC";
import { PROCESS_NOTE_PHASES_D, NEW_JOINER_PROCESS_NOTE } from "./processNoteDtpD";
export type { NewJoinerChecklistItem, NewJoinerDay, NewJoinerSection } from "./processNoteDtpD";
export { NEW_JOINER_PROCESS_NOTE };

// Phase 4 (Mutual Funds) is split across two chunk files because it alone is
// over 100KB. It is put back together here, in topic order, so the browser
// sees one phase with topics 4.1 to 4.16.
const PROCESS_NOTE_PHASE_4: ProcessNotePhase = {
  ...PROCESS_NOTE_PHASE_4_FIRST,
  topics: [...PROCESS_NOTE_PHASE_4_FIRST.topics, ...PROCESS_NOTE_PHASE_4_REST_TOPICS],
};

export const PROCESS_NOTE_PHASES: ProcessNotePhase[] = [
  ...PROCESS_NOTE_PHASES_A,
  PROCESS_NOTE_PHASE_4,
  PROCESS_NOTE_PHASE_5,
  ...PROCESS_NOTE_PHASES_C,
  ...PROCESS_NOTE_PHASES_D,
];

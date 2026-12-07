"""Methodology step 2: check the uploaded files belong together.

Pure functions over parsed file summaries. No I/O, no guessing: an unknown
investor or a folio/scheme pair seen twice is reported, never silently merged.

A file summary names the investor printed on that file and the holdings it
reports (folio plus scheme, plus ISIN when the file states one). The checks:

* different investors: every named investor must be the same person, or share
  a member with every other file (a joint account "A / B" shares a member with
  a file naming "A"). Files that name nobody do not block the run; they are
  listed so the caller can say so.
* same money twice: the same folio plus scheme (or the same folio plus ISIN,
  which also catches a scheme name spelt differently on two platforms) on two
  files. It blocks the run when two transaction sources report it. A
  FundsIndia valuation is a cross-check of holdings already reported, so a
  match against it is flagged but does not block. PMS factsheets are resolved
  by as-on date by the engine, so a match between them is flagged, not blocked.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

# Sources whose rows are a full transaction history (or, for Prudent, the only
# input). The same folio plus scheme on two of these is the same money twice.
TRANSACTION_SOURCES = frozenset({"fundsindia-ledger", "proaffluence-ledger", "prudent-valuation"})
# A valuation only cross-checks holdings already reported: a match is expected.
CROSSCHECK_SOURCES = frozenset({"fundsindia-valuation"})
# PMS factsheets for one account are resolved by as-on date by the engine.
PMS_SOURCES = frozenset({"pms-factsheet"})

# Engine `kind` values (app.report.client_report) mapped to upload slots, used
# when the caller does not label the files itself.
KIND_TO_SOURCE = {
    "fundsindia_ledger": "fundsindia-ledger",
    "mf_txn": "proaffluence-ledger",
    "client_wise": "prudent-valuation",
    "folio_wise": "fundsindia-valuation",
    "transaction_wise": "fundsindia-valuation",
    "mf_summary": "fundsindia-valuation",
}


def normalize_investor(name: str) -> str:
    """Case, spacing and punctuation insensitive investor name."""
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9/ ]", "", (name or "").lower())).strip()


def investor_members(name: str) -> frozenset[str]:
    """Members named on a file: a joint account "A / B" names both A and B."""
    return frozenset(p for p in (m.strip() for m in normalize_investor(name).split("/")) if p)


def normalize_folio(folio: str) -> str:
    """Folio as printed, without spaces, uppercased. Never re-keyed or guessed."""
    return re.sub(r"\s+", "", (folio or "").upper())


def normalize_scheme(name: str) -> str:
    """Scheme name, case and punctuation insensitive."""
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", (name or "").lower())).strip()


def normalize_isin(isin: str) -> str:
    return re.sub(r"\s+", "", (isin or "").upper())


@dataclass(frozen=True)
class Holding:
    folio: str
    scheme: str
    isin: str = ""


@dataclass
class FileSummary:
    filename: str
    investor: str = ""  # investor named in the file; "" when the file states none
    source: str = ""  # upload slot id, e.g. "fundsindia-ledger"; "" when unknown
    holdings: list[Holding] = field(default_factory=list)


@dataclass
class Duplicate:
    folio: str  # folio as printed in the first file that reported it
    scheme: str  # scheme as printed in the first file that reported it
    files: list[str]
    sources: list[str]
    blocking: bool


@dataclass
class BelongingResult:
    """Outcome of check_belonging. `ok` is False only when the run must stop."""

    ok: bool
    investors: list[tuple[str, list[str]]]  # (investor as printed, files naming them)
    duplicates: list[Duplicate]
    unknown_investor_files: list[str]

    @property
    def multi_investor(self) -> bool:
        return len(self.investors) > 1

    @property
    def blocking_duplicates(self) -> list[Duplicate]:
        return [d for d in self.duplicates if d.blocking]

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "investors": [{"investor": inv, "files": files} for inv, files in self.investors],
            "duplicates": [
                {"folio": d.folio, "scheme": d.scheme, "files": d.files,
                 "sources": d.sources, "blocking": d.blocking}
                for d in self.duplicates
            ],
            "unknown_investor_files": self.unknown_investor_files,
        }


def _holding_keys(holding: Holding) -> set[tuple[str, str, str]]:
    folio = normalize_folio(holding.folio)
    if not folio:
        return set()
    keys = {("scheme", folio, normalize_scheme(holding.scheme))}
    if normalize_isin(holding.isin):
        keys.add(("isin", folio, normalize_isin(holding.isin)))
    return keys


def check_belonging(summaries: list[FileSummary]) -> BelongingResult:
    """Check parsed file summaries belong to one investor with no money twice."""
    # --- investors: group files by member set; files are compatible when their
    # member sets overlap (joint accounts share a member with single ones). A
    # joint file bridges the groups of its members, so merge with union-find.
    parent: list[int] = []

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    named: list[tuple[set[str], str, str]] = []  # members, display name, file
    unknown: list[str] = []
    for s in summaries:
        members = investor_members(s.investor)
        if not members:
            unknown.append(s.filename)
            continue
        named.append((members, s.investor.strip(), s.filename))
        parent.append(len(parent))
    for i, (members, _display, _file) in enumerate(named):
        for j in range(i):
            if members & named[j][0]:
                parent[find(i)] = find(j)
    grouped: dict[int, list] = {}
    for i, (members, display, filename) in enumerate(named):
        root = find(i)
        if root not in grouped:
            grouped[root] = [set(), display, []]
        grouped[root][0] |= members
        grouped[root][2].append(filename)
    investors = [(display, files) for _members, display, files in grouped.values()]

    # --- same money twice: same folio plus scheme (or folio plus ISIN) on two files.
    # A pair can collide on both keys at once, so duplicates are keyed by the
    # first holding's identity (ISIN when stated, else scheme), not by the key.
    def _identity(holding: Holding) -> tuple[str, str, str]:
        folio = normalize_folio(holding.folio)
        if normalize_isin(holding.isin):
            return ("isin", folio, normalize_isin(holding.isin))
        return ("scheme", folio, normalize_scheme(holding.scheme))

    seen: dict[tuple[str, str, str], tuple[int, Holding]] = {}
    found: dict[tuple[str, str, str], Duplicate] = {}
    for i, s in enumerate(summaries):
        for h in s.holdings:
            for key in _holding_keys(h):
                if key not in seen:
                    seen[key] = (i, h)
                    continue
                j, first = seen[key]
                if j == i:
                    continue
                dup = found.get(_identity(first))
                if dup is None:
                    dup = found[_identity(first)] = Duplicate(
                        folio=first.folio, scheme=first.scheme,
                        files=[summaries[j].filename], sources=[summaries[j].source],
                        blocking=False)
                if s.filename not in dup.files:
                    dup.files.append(s.filename)
                    dup.sources.append(s.source)
    duplicates = list(found.values())
    for dup in duplicates:
        # Blocks when two transaction sources report it. A cross-check file or
        # a PMS factsheet in the group never blocks on its own; an unknown
        # source cannot prove it is a cross-check, so it counts as a transaction
        # source (fail closed).
        txn = sum(1 for src in dup.sources if src in TRANSACTION_SOURCES or not src)
        dup.blocking = txn >= 2

    ok = len(investors) <= 1 and not any(d.blocking for d in duplicates)
    return BelongingResult(ok=ok, investors=investors, duplicates=duplicates,
                           unknown_investor_files=unknown)


def summaries_from_parse_result(
    data: dict[str, Any],
    slot_pairs: list[tuple[str, str]] | None = None,
) -> list[FileSummary]:
    """Build file summaries from a parse_files result.

    Investor: the holder read per file, falling back to the investor stamped on
    its rows. Source: the upload slot for the file when the caller labels it,
    else the engine `kind`. Holdings: one per row, keyed by the row's folio,
    scheme and ISIN. Rows the engine already merged across files stay under
    the first file, so a duplicate the engine silently merged is not visible
    here; the pure check above still catches it on per-file summaries (the
    commit 1 parsers produce those before any merge).
    """
    pairs = list(slot_pairs or [])
    used = [False] * len(pairs)

    def slot_for(filename: str) -> str:
        for i, (name, slot) in enumerate(pairs):
            if not used[i] and name == filename:
                used[i] = True
                return slot
        return ""

    summaries: list[FileSummary] = []
    by_name: dict[str, FileSummary] = {}
    for sf in data.get("source_files") or []:
        name = (sf.get("name") or "").strip()
        if not name:
            continue
        summary = FileSummary(
            filename=name,
            investor=(sf.get("holder") or "").strip(),
            source=slot_for(name) or KIND_TO_SOURCE.get((sf.get("kind") or "").strip(), ""),
        )
        summaries.append(summary)
        by_name[name] = summary
    for row in data.get("rows") or []:
        src = (row.get("source_file") or "").strip()
        if not src:
            continue
        summary = by_name.get(src)
        if summary is None:
            summary = FileSummary(filename=src)
            summaries.append(summary)
            by_name[src] = summary
        folio = (row.get("folio") or "").strip()
        if not folio or folio == "-":
            continue
        summary.holdings.append(Holding(
            folio=folio, scheme=(row.get("name") or "").strip(),
            isin=(row.get("isin") or "").strip()))
    for summary in summaries:
        if not summary.investor:
            invs = {normalize_investor(r.get("investor") or "")
                    for r in data.get("rows") or []
                    if (r.get("source_file") or "").strip() == summary.filename
                    and (r.get("investor") or "").strip()}
            if len(invs) == 1:
                summary.investor = next(iter(invs))
    return summaries

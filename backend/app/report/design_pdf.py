"""The Fund Horizon client report, drawn exactly to the "Report design" Figma file (A4 landscape, 1684 x 1190 design px).
Every coordinate below is a design px; the canvas works in points (1 px = 0.5 pt). Google Sans only (CLAUDE.md): the design's
Inter / Quicksand are replaced by BODY_FONT / BOLD_FONT, Medium weights use the regular face, Semi Bold the bold one."""
from __future__ import annotations

import hashlib
import json
import io
import re
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

from reportlab.lib.colors import Color, HexColor, white
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas as rl_canvas

from app.report.fonts import BODY_FONT, BOLD_FONT

ASSETS = Path(__file__).resolve().parent / "assets"
W, H, S = 1684, 1190, 0.5
NAVY, GREEN, MUTED, RED, RULE = "#132b46", "#24734c", "#5b6877", "#b13636", "#d8dfe5"
BAND, TOTAL, PINK, AMBER = "#f2f5f7", "#eaf2ec", "#fbeeee", "#8a6a1d"
IVORY, SOFT, DARK = "#e6e4de", "#c1c2be", "#1b1d1e"
LEFT, RIGHT = 64, 1620
BODY_TOP, BODY_BOT = 255.4, 1100
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")


def long_date(s: str | None) -> str:
    """'16 Nov 2026' -> '16 November 2026' (anything else is returned as it is)."""
    m = re.fullmatch(r"\s*(\d{1,2}) ([A-Za-z]{3}) (\d{4})\s*", s or "")
    if not m:
        return s or ""
    full = next((n for n in MONTHS if n[:3].lower() == m[2].lower()), m[2])
    return f"{int(m[1]):02d} {full} {m[3]}"


def _d(s: str | None) -> date | None:
    m = re.fullmatch(r"\s*(\d{1,2}) ([A-Za-z]{3}) (\d{4})\s*", s or "")
    if m:
        try:
            return date(int(m[3]), next(i for i, n in enumerate(MONTHS, 1) if n[:3].lower() == m[2].lower()), int(m[1]))
        except (ValueError, StopIteration):
            return None
    m = re.fullmatch(r"\s*(\d{2})-(\d{2})-(\d{4})\s*", s or "")
    try:
        return date(int(m[3]), int(m[2]), int(m[1])) if m else date.fromisoformat((s or "")[:10])
    except ValueError:
        return None


def ymd(a: date | None, b: date | None, short: bool = True) -> str:
    """Elapsed time a -> b as '4y 4m 19d' (short) or '4 years, 4 months, 19 days'."""
    if not a or not b or b < a:
        return ""
    from app.report.client_report import _dur  # the one calendar-duration formatter; always years, months and days

    return _dur(a, b, short)


@lru_cache(maxsize=4)
def _panel(side: str) -> bytes:
    """The cover art with the design's horizontal fade into the page colour, baked once as a JPEG (634 x 1190 px at 2x)."""
    from PIL import Image

    pw, ph, k = 634, 1190, 2
    art = Image.open(ASSETS / "design-cover-art.jpg").convert("RGB")
    sc = max(pw * k / art.width, ph * k / art.height)
    art = art.resize((round(art.width * sc), round(art.height * sc)), Image.LANCZOS)
    left, top = (art.width - pw * k) // 2, (art.height - ph * k) // 2
    art = art.crop((left, top, left + pw * k, top + ph * k))
    bg = Image.new("RGB", art.size, (27, 29, 30))
    stops = ((0, 1), (.2, 0), (1, 0)) if side == "opening" else ((0, 0), (.8, 0), (1, 1))
    ramp = bytearray()
    for x in range(art.width):
        t = x / (art.width - 1)
        a = next((a0 + (a1 - a0) * (t - t0) / (t1 - t0) for (t0, a0), (t1, a1) in zip(stops, stops[1:]) if t0 <= t <= t1), stops[-1][1])
        ramp.append(round(a * 255))
    mask = Image.frombytes("L", (art.width, 1), bytes(ramp)).resize(art.size)
    buf = io.BytesIO()
    Image.composite(bg, art, mask).save(buf, "JPEG", quality=90)
    return buf.getvalue()


@lru_cache(maxsize=8)
def _img(name: str) -> ImageReader:
    """Shared readers: ReportLab keeps the decoded pixels on the reader, so a warm rebuild skips decoding the logo and cover art."""
    return ImageReader(io.BytesIO(_panel(name)) if name in ("opening", "closing") else str(ASSETS / name))


class Pages:
    """Draws design pages. y grows downward in design px; `flow` pages repeat the heading and start a new page on overflow."""

    def __init__(self, data: dict[str, Any], total: int | None) -> None:
        self.data, self.total = data, total
        lay = data.get("layout") or {}
        self.fs = float(lay.get("font_scale") or 1)
        mg = {k: float(v) for k, v in (lay.get("margins_mm") or {}).items()}
        mm = 72 / 25.4 / S  # px per mm
        dl, dr = (mg.get("left", 10) - 10) * mm, (mg.get("right", 10) - 10) * mm  # the panel's defaults (10 mm) are the design's margins
        self.mx, self.mw = (RIGHT - LEFT - dl - dr) / (RIGHT - LEFT), LEFT + dl
        self.top, self.bot = BODY_TOP + (mg.get("top", 10) - 10) * mm, BODY_BOT - (mg.get("bottom", 13) - 13) * mm
        self.indent = float(lay.get("indent_mm") or 0) * mm
        self.edits = [(str(a), str(b)) for a, b in (lay.get("edits") or {}).items() if a]
        self.hidden = {str(x).strip() for x in lay.get("hidden_rows") or []}
        self.raw = False
        self.buf = io.BytesIO()
        self.cv = rl_canvas.Canvas(self.buf, pagesize=(W * S, H * S))
        if total is None:  # measuring pass: only page counts matter, so skip the (slow) image encoding
            self.cv.drawImage = lambda *a, **k: None
        self.cv.setTitle(f"Portfolio Valuation Report - {(data.get('client') or {}).get('name') or 'Client'}")
        self.n = 0  # numbered (non-cover) pages drawn
        self.y = 0.0
        self.head: tuple[str, str, str] = ("", "", "")
        self.again = None  # called after a flow page break to repeat a table heading
        self.new_ranges: dict[str, tuple[int, int]] = {}
        self.sec = 0  # section number of the page being drawn (the design's "01".."12")
        self.order: list[str] = []  # section keys this build prints, in print order (set by _pass)
        self.ranges: dict[str, tuple[int, int]] = {}  # annex file id -> its page range in the finished report (known after pass 1)

    # ---- primitives ---------------------------------------------------------------------------------------------
    def X(self, x: float) -> float:
        return x * S if self.raw else (self.mw + (x - LEFT) * self.mx) * S

    def Wd(self, w: float) -> float:
        return w * S if self.raw else w * self.mx * S

    def rect(self, x, y, w, h, fill=None, stroke=None, sw=1, r=0):
        c = self.cv
        if fill:
            c.setFillColor(HexColor(fill))
        if stroke:
            c.setStrokeColor(HexColor(stroke))
            c.setLineWidth(sw * S)
        args = (self.X(x), (H - y - h) * S, self.Wd(w), h * S)
        (c.roundRect(*args, r * S, stroke=bool(stroke), fill=bool(fill)) if r else c.rect(*args, stroke=bool(stroke), fill=bool(fill)))

    def line(self, x, y, w, col=RULE, sw=1):
        self.rect(x, y, w, sw, fill=col)

    def txt(self, x, y, s, size, bold=False, col=NAVY, al="l", w=0, ls=0.0, k=True, lh=1.35):
        """One line. x/w: left edge and box width (for right / centre alignment); y: top of a line box of height lh*size."""
        for a, b in self.edits:
            s = s.replace(a, b)
        s = str(s)
        size = size * (self.fs if k and not self.raw else 1)
        font = BOLD_FONT if bold else BODY_FONT
        pt, cs = size * S, ls * size * S / 100
        avail = self.Wd(w) if w else 0
        tw = stringWidth(s, font, pt) + cs * len(s)
        if avail and tw > avail:  # never spill out of the cell: shrink to fit (down to 70%), then clip with an ellipsis
            f = max(avail / tw, 0.7)
            pt, cs, tw = pt * f, cs * f, tw * f
            while tw > avail and len(s) > 1:
                s = s[:-2].rstrip() + "…"
                tw = stringWidth(s, font, pt) + cs * len(s)
        x0 = self.X(x)
        x0 += (avail - tw) if al == "r" and avail else (avail - tw) / 2 if al == "c" and avail else 0
        c = self.cv
        c.setFillColor(HexColor(col))
        t = c.beginText(x0, (H - y - 1.03 * size * lh / 1.35) * S)
        t.setFont(font, pt)
        t.setCharSpace(cs)
        t.textOut(s)
        c.drawText(t)

    def para(self, x, y, w, s, size, bold=False, col=MUTED, lh=1.35, al="l") -> float:
        """Wrapped text; returns the y below it."""
        for a, b in self.edits:
            s = s.replace(a, b)
        sz = size * self.fs
        for ln in (ln for p in str(s).split("\n") for ln in (simpleSplit(p, BOLD_FONT if bold else BODY_FONT, sz * S, self.Wd(w)) or [""])):
            self.txt(x, y, ln, size, bold, col, al, w, k=True, lh=lh)
            y += sz * lh
        return y

    def pheight(self, w, s, size, bold=False, lh=1.35) -> float:
        return len([1 for p in str(s).split("\n") for _ in (simpleSplit(p, BOLD_FONT if bold else BODY_FONT, size * self.fs * S, self.Wd(w)) or [""])]) * size * self.fs * lh

    # ---- page chrome --------------------------------------------------------------------------------------------
    def new_page(self, num: str, title: str, tag: str = "PORTFOLIO VALUATION REPORT") -> None:
        if self.n or self.cv.getPageNumber() > 1 or getattr(self, "_started", False):
            self.cv.showPage()
        self._started = True
        self.n += 1
        c = self.data.get("client") or {}
        tf = (self.data.get("matrices") or {}).get("timeframe") or {}
        self.raw = True
        self.rect(0, 0, W, H, fill="#ffffff")
        self.cv.drawImage(_img("design-logo.png"), 64 * S, (H - 40 - 82.4) * S, 170 * S, 82.4 * S, mask="auto", preserveAspectRatio=True, anchor="w")
        self.txt(RIGHT - 300, 40.7, "PRIVATE CLIENT REPORTING", 14, True, GREEN, "r", 300, lh=1.4)
        self.txt(RIGHT - 600, 66.7, c.get("name") or "Client", 19, False, NAVY, "r", 600, lh=1.4)
        self.txt(RIGHT - 500, 99.7, f"Valuation as at {long_date(c.get('date') or tf.get('valuation_date'))}", 16, False, MUTED, "r", 500, lh=1.4)
        self.rect(LEFT, 146.4, RIGHT - LEFT, 2, fill=NAVY)
        self.txt(LEFT, 186.4, num, 18, True, GREEN, lh=1.4)
        tx = LEFT + 39 + (4 if len(num) > 2 else 0)
        self.txt(tx, 172.4, title, 38, False, NAVY, lh=1.4)
        self.txt(RIGHT - 700, 189.9, tag, 13, False, MUTED, "r", 700, lh=1.4)
        self.line(LEFT, 1125, RIGHT - LEFT)
        self.txt(LEFT, 1139, "FUND HORIZON  /  ARN 345439", 13, True, NAVY, lh=1.4)
        gen = tf.get("generated_at") or ""
        self.txt(LEFT, 1139, f"Private & confidential · Generated {gen}", 13, False, MUTED, "c", RIGHT - LEFT, lh=1.4)
        self.txt(RIGHT - 120, 1138, f"{self.n + 1:02d} / {(self.total or self.n) + 2:02d}", 14, True, NAVY, "r", 120, lh=1.4)  # physical pages: front and back covers count
        self.raw = False
        self.head = (num, title, tag)
        self.y = self.top

    def nxt(self) -> str:
        self.sec += 1
        return f"{self.sec:02d}"

    def section(self, num: str, title: str, tag: str) -> None:
        """Continuous flow: a section starts under the previous one when enough page is left, else on a new page."""
        if not self.n or self.bot - self.y < 280:
            return self.new_page(num, title, tag)
        self.y += 36
        self.line(LEFT, self.y, RIGHT - LEFT)
        self.txt(LEFT, self.y + 30, num, 16, True, GREEN, lh=1.4)
        self.txt(LEFT + 36, self.y + 18, title, 30, False, NAVY, lh=1.4)
        self.head, self.y = (num, title, tag), self.y + 84

    def room(self, h: float) -> None:
        """Make sure h px fit below y, else continue on a fresh page with the same heading (and repeat a table heading)."""
        if self.y + h > self.bot and self.y > self.top + 1:
            self.new_page(*self.head)
            if self.again:
                self.again()

    # ---- covers -------------------------------------------------------------------------------------------------
    def covers(self, opening: bool) -> None:
        c, tf = self.data.get("client") or {}, (self.data.get("matrices") or {}).get("timeframe") or {}
        if self.cv.getPageNumber() > 1 or getattr(self, "_started", False):
            self.cv.showPage()
        self._started = True
        self.raw = True
        self.rect(0, 0, W, H, fill=DARK)
        px = 1050 if opening else 0
        self.cv.drawImage(_img("opening" if opening else "closing"), px * S, 0, 634 * S, H * S)
        name, val = c.get("name") or "Client", long_date(c.get("date") or tf.get("valuation_date"))
        fam = self.data.get("family") or ""
        logo = _img("design-logo-ivory.png")
        if opening:
            x = 1112
            self.line(x, 69.5, 34, "#a6aba7")
            self.txt(1160, 62, "WEALTH WITH PERSPECTIVE", 12, True, "#bdc2bd", ls=1.7, lh=1.3)
            self.para(x, 94, 510, "Clarity today.\nPossibility tomorrow.", 44, False, IVORY, lh=1.14)
            self.para(x, 210, 510, "A clear view of your portfolio,\nwith your future in focus.", 18, False, "#c1c5c1", lh=1.45)
            self.cv.saveState()  # the design crops the logo's own tagline (a text line replaces it)
            clip = self.cv.beginPath()
            clip.rect(108 * S, (H - 54 - 101) * S, 290 * S, 101 * S)
            self.cv.clipPath(clip, stroke=0, fill=0)
            self.cv.drawImage(logo, 108 * S, (H - 54 - 117.4) * S, 290 * S, 117.4 * S, mask="auto")
            self.cv.restoreState()
            self.txt(88, 179.4, "Your Future Our Focus", 24, False, SOFT, "c", 330, lh=1.3)
            end = ((tf.get("valuation_date") or c.get("date") or "").split() or ["", "", ""])
            self.txt(88, 281.3, f"PRIVATE CLIENT STATEMENT  /  {(MONTHS[(_d(c.get('date')) or date.today()).month - 1]).upper()} {(_d(c.get('date')) or date.today()).year}", 18, True, SOFT, ls=1.5, lh=1.3)
            self.para(88, 326.3, 866, "Portfolio\nvaluation report", 116, False, IVORY, lh=1.08)
            self.txt(88, 598.3, "Consolidated & folio wise", 28, False, SOFT, lh=1.3)
            self.txt(88, 705.1, "PREPARED EXCLUSIVELY FOR", 17, True, SOFT, ls=1.4, lh=1.3)
            self.txt(88, 745.1, name, 46, False, IVORY, lh=1.26)
            if fam:
                self.txt(88, 821.1, f"Family member · {fam}", 24, False, SOFT, lh=1.35)
            self.line(88, 871.1, 866, "#494d4d")
            self.txt(88, 890.1, "VALUATION DATE", 16, False, SOFT, ls=1.1, lh=1.3)
            self.txt(88, 916.1, val, 27, False, SOFT, lh=1.3)
            self.txt(537, 890.1, "RELATIONSHIP SINCE", 16, False, SOFT, ls=1.1, lh=1.3)
            self.txt(537, 916.1, long_date(c.get("inception") or tf.get("inception_date")), 27, False, SOFT, lh=1.3)
            self.txt(88, 969.1, f"Reporting period · {long_date(c.get('inception') or tf.get('inception_date'))} – {val}", 22, False, SOFT, lh=1.35)
            self.line(88, 1070, 866, "#494d4d")
            self.txt(88, 1081, f"AMFI-registered Mutual Fund Distributor · ARN {c.get('arn') or '345439'}", 18, False, "#a9aca9", lh=1.3)
            self.txt(88, 1114, f"Private & confidential · Generated {tf.get('generated_at') or ''}", 16, False, "#a9aca9", lh=1.35)
        else:
            self.line(62, 69.5, 34, "#a6aba7")
            self.txt(110, 62, "YOUR FUTURE. YOUR PRIORITIES.", 12, True, "#bdc2bd", ls=1.7, lh=1.3)
            self.para(62, 94, 510, "More than wealth.\nA life of possibility.", 44, False, IVORY, lh=1.14)
            self.para(62, 210, 510, "Your portfolio is part of the picture.\nThe life you want to live is the purpose.", 18, False, "#c1c5c1", lh=1.45)
            self.cv.drawImage(logo, 750 * S, (H - 54 - 117.4) * S, 290 * S, 117.4 * S, mask="auto")
            self.txt(730, 212.8, "FUND HORIZON  /  PRIVATE CLIENT REPORTING", 18, True, SOFT, ls=1.5, lh=1.3)
            self.txt(730, 245.8, "Your Future", 148, False, IVORY, ls=-1.5, lh=1.06)
            self.txt(730, 412.8, "Our Focus", 148, False, IVORY, ls=-1.5, lh=1.06)
            self.rect(730, 611.2, 866, 216, fill="#242728", stroke="#3c4141")
            self.txt(757, 636.2, "PREPARED FOR", 16, True, SOFT, ls=1.4, lh=1.3)
            self.txt(757, 667.2, name, 42, False, IVORY, lh=1.25)
            if fam:
                self.txt(757, 730.2, f"Family member · {fam}", 23, False, SOFT, lh=1.35)
            self.txt(757, 771.2, f"Valuation as at {val}", 23, False, SOFT, lh=1.35)
            self.txt(730, 868.6, "For questions about your statement, contact Fund Horizon.", 23, False, SOFT, lh=1.35)
            self.txt(730, 908.6, str(c.get("phone") or "9920406408"), 44, False, IVORY, lh=1.25)
            self.txt(730, 972.6, f"AMFI-registered Mutual Fund Distributor · ARN {c.get('arn') or '345439'}", 19, False, "#a9aca9", lh=1.3)
            self.line(730, 1039, 866, "#494d4d")
            self.txt(730, 1050, "Fund Horizon is an execution-only distributor and is not a SEBI-registered investment adviser.", 17, False, "#a9aca9", lh=1.4)
            self.txt(730, 1084, "Investments in Mutual Funds are subject to Market Risks. Read all scheme related documents carefully.", 17, False, "#a9aca9", lh=1.4)
            self.txt(730, 1118, "PRIVATE & CONFIDENTIAL  /  FOR THE NAMED CLIENT ONLY", 14, False, "#a9aca9", ls=1, lh=1.3)
        self.raw = False

    # ---- tables -------------------------------------------------------------------------------------------------
    def thead(self, cols, labels, h=38, fill=BAND, col=MUTED, size=13, bold=False, y=None, x=LEFT, w=RIGHT - LEFT):
        y = self.y if y is None else y
        if fill:
            self.rect(x, y, w, h, fill=fill)
        for (x0, x1, al), lb in zip(cols, labels):
            if lb:
                lines = lb.split("\n")
                top = y + (h - len(lines) * size * 1.35) / 2
                for i, ln in enumerate(lines):
                    self.txt(x0, top + i * size * 1.35, ln, size, bold, col, al, x1 - x0)
        self.y = y + h

    def row(self, cols, cells, h, fill=None, size=16, bold=False, rule=None, y=None, x=LEFT, w=RIGHT - LEFT):
        """cells: str or (str, colour[, bold]); a cell with a newline is two lines of the cell's style."""
        y = self.y if y is None else y
        if fill:
            self.rect(x, y, w, h, fill=fill)
        if rule:
            self.line(x, y + h - 1, w, rule)
        for (x0, x1, al), cell in zip(cols, cells):
            s, colr, b = (cell, NAVY, bold) if isinstance(cell, str) else (cell[0], cell[1], cell[2] if len(cell) > 2 else bold)
            if s in (None, ""):
                continue
            lines = str(s).split("\n")
            top = y + (h - len(lines) * size * 1.35) / 2
            for i, ln in enumerate(lines):
                self.txt(x0, top + i * size * 1.35, ln, size, b, colr, al, x1 - x0)
        self.y = y + h

    def band(self, h, fill=BAND, y=None):
        y = self.y if y is None else y
        self.rect(LEFT, y, RIGHT - LEFT, h, fill=fill)
        return y

    def gap(self, n=23):
        self.y += n

    def note(self, s, size=14, col=MUTED, lh=1.5):
        self.room(self.pheight(RIGHT - LEFT, s, size, lh=lh))
        self.y = self.para(LEFT, self.y, RIGHT - LEFT, s, size, False, col, lh)

    def heading(self, s, size=23, x=LEFT, gap=12):
        self.room(size * 1.4 + gap + 40)
        self.txt(x + self.indent, self.y, s, size, False, NAVY)
        self.y += size * 1.35 + gap


# ======================================================================================================================
# sections
# ======================================================================================================================
from app.report.client_report import ind, summarize  # noqa: E402
from app.report.fy_matrix import _cls  # noqa: E402

# ---- Client XIRR Summary Report: methodology step 10 page order -------------------------------------------
# WIRING POINT (build_client_report in app/report/client_report.py, owned by another builder): for the XIRR
# report, pass data["sections"] = list(XIRR_SECTION_ORDER). build_client_report hands its order straight to
# build() below, so the XIRR report prints exactly these sections, in this order, and nothing else.
# Benchmark, stress, risk, charts, heatmap, cashflow and transactions are not in this order: they are not
# printed in the XIRR report. Page 1 is the overview (portfolio at a glance, MF year wise is the "fy"
# section, PMS rows, asset allocation, member wise) plus footnotes; page 2 is the MF summary by
# sub category ("alloc") plus holdings with units; page 3 is schemes fully redeemed or switched out
# ("exited"); page 4 is the PMS factsheets, unchanged. No stock section. No Portfolio column.
XIRR_SECTION_ORDER = ("kpi", "summary", "pms", "fy", "alloc", "holdings", "exited", "factsheets", "notes")


def xirr_order(order: list[str]) -> list[str]:
    """Reduce any section order to the step 10 order: keep only the XIRR sections, in step 10 order."""
    return [k for k in XIRR_SECTION_ORDER if k in order]


GROUPS = (("overview", "Portfolio overview", ("kpi", "summary", "pms")), ("holdings", "Consolidated holdings", ("holdings",)),
          ("fy", "Financial-year summary", ("fy",)), ("alloc", "Asset allocation", ("alloc",)), ("charts", "Portfolio analytics", ("charts",)),
          ("benchmark", "Benchmark comparison", ("benchmark",)), ("heatmap", "Category valuation & gains", ("heatmap",)),
          ("cashflow", "Investment & cash-flow activity", ("cashflow",)), ("risk", "Quality & risk metrics", ("risk",)),
          ("stress", "Stress tests & observations", ("stress",)), ("exited", "Schemes fully redeemed or switched out", ("exited",)),
          ("notes", "PMS strategy & disclosures", ("factsheets", "notes")),
          ("transactions", "Transaction report", ("transactions",)))
PCT = lambda v, d=2: "—" if v is None else f"{v:.{d}f}%"  # noqa: E731
TONE = lambda v: GREEN if (v or 0) >= 0 else RED  # noqa: E731
DASH = "—"


def _cr(v: float) -> str:
    return f"{v / 1e7:.2f}"


def _mon(iso: str) -> str:
    m = re.match(r"(\d{4})-(\d{2})", iso or "")
    return f"{MONTHS[int(m[2]) - 1][:3]}-{m[1][2:]}" if m else (iso or "")


def overview(p: Pages, keys, nums) -> None:
    d = p.data
    t, c, mat = summarize(d), d["client"], d.get("matrices") or {}
    tf, fy = mat.get("timeframe") or {}, mat.get("fy") or {}
    vd, inc = _d(c.get("date")), _d(c.get("inception"))
    rows = d["rows"]
    if "kpi" in keys:
        y = p.band(190, NAVY)
        p.txt(96, y + 28, "TOTAL PORTFOLIO VALUE", 14, False, "#becbd8")
        p.txt(96, y + 57, "₹" + ind(t["value"]), 54, False, "#ffffff", w=1000)
        p.txt(96, y + 139, f"As at {long_date(c.get('date'))} · {len(rows)} schemes", 17, False, "#d9e2ea")
        p.txt(1158, y + 37.5, "UNREALISED GAIN / (LOSS)", 14, False, "#becbd8")
        p.txt(1158, y + 68.5, ("+" if t["gain"] >= 0 else "-") + "₹" + ind(abs(t["gain"])), 34, False, "#91dbb5", w=440)
        p.txt(1158, y + 126.5, f"{PCT(t['abs_ret'])} absolute return", 19, False, "#91dbb5")
        p.y = y + 190 + 23
        net = d.get("net_investment")
        _sub1 = "PORTFOLIO" in (fy.get("since_abs") or []) and (fy.get("since") or {}).get("PORTFOLIO") is not None
        _ret_card = (("ABSOLUTE RETURN", f"{fy['since']['PORTFOLIO']:.2f}% ^", GREEN, 25, "Absolute return (under one year)")
                     if _sub1 else
                     ("ANNUALISED RETURN", DASH if d.get("xirr") is None else f"{d['xirr']:.2f}% p.a.", GREEN, 25, "Mutual fund XIRR (PMS excluded)" if d.get("xirr_scope") else "Portfolio XIRR"))
        cards = [("NET INVESTMENT", "₹" + ind(net), NAVY, 25, "Purchases less withdrawals") if net is not None else ("INVESTED AMOUNT", "₹" + ind(t["invested"]), NAVY, 25, "Since inception"),
                 _ret_card,
                 ("RELATIONSHIP SINCE", c.get("inception") or DASH, NAVY, 25, ymd(inc, vd, False)),
                 ("REPORTING PERIOD", f"{c.get('inception') or DASH} – {c.get('date') or DASH}", NAVY, 19, f"{tf.get('span_days') or (vd - inc).days if vd and inc else ''} days · Since inception")]
        for i, (lb, v, col, sz, sub) in enumerate(cards):
            x = LEFT + 389 * i
            p.rect(x, p.y, 389, 102 if i < 3 else 94, stroke=RULE)
            p.txt(x + 21, p.y + 8, lb, 13, True, MUTED, w=350)
            p.txt(x + 21, p.y + 33 + (3 if sz == 19 else 0), v, sz, True, col, w=350)
            p.txt(x + 21, p.y + 74 - (8 if sz == 19 else 0), sub, 15, False, MUTED, w=350)
        p.y += 102 + 23
    if "summary" in keys:
        pr = [r for r in rows if r.get("asset_class") == "PMS"]
        if pr:
            ons = sorted({ymd_iso(r.get("to_date")) for r in pr if ymd_iso(r.get("to_date"))})
            mixed = len(ons) > 1 or any(not ymd_iso(r.get("to_date")) for r in pr)
            tc, tw, tv = (sum(float(r.get(k) or 0) for r in pr) for k in ("invested", "div_payout", "value"))
            p.room(32 + 38 + 49 * (len(pr) + 2) + 60)
            p.txt(LEFT, p.y, "PMS Summary" + (f" — as on {dmy(ons[0])}" if ons and not mixed else " — see each account's own as-on date"), 24, False, NAVY, lh=1.35)
            p.y += 32
            fsrc = {str(f.get("source", "")).strip(" -"): f for f in d.get("factsheets") or []}

            def perf(r):  # the provider's printed performance columns, as printed; none when two accounts share a strategy name
                if sum(1 for x in pr if x["name"] == r["name"]) > 1:
                    return []
                for it in (fsrc.get(str(r["name"])[:120].strip(" -")) or {}).get("items", []):
                    if str(it.get("label", "")).endswith("returns (IRR)"):
                        return [(m[2], float(m[3])) for seg in str(it.get("value", "")).split(" | ") if (m := re.match(r"^(\s*)(.*?) (-?\d+(?:\.\d+)?)%$", seg))]
                return []

            cols = [(64, 452, "l"), (452, 552, "l"), (552, 650, "r"), (650, 750, "r"), (750, 860, "r"), (860, 940, "r"), (940, 1050, "r"), (1050, 1160, "r"), (1160, 1458.8, "r")]
            p.thead(cols, ["Provider / strategy", "Account", "Inception", "As on (value date)", "Contribution (₹)", "Withdrawal (₹)", "Value (₹)", "Profit / (loss) (₹)", "XIRR since inception"], 38, size=13)
            srcs = []
            for r in pr:
                inv, wd, val = float(r.get("invested") or 0), float(r.get("div_payout") or 0), float(r.get("value") or 0)
                pf = perf(r)
                incep = next(((k, v) for k, v in pf if k.lower().startswith("since")), None)
                if incep is None and r.get("ann_ret"):
                    incep = ("Since inception", float(r["ann_ret"]))
                when = f"as on {dmy(r['to_date'])}" if r.get("to_date") else "date not stated"
                srcs.append(f"{r['name'].split(' - ', 1)[-1]} — " + (f"Since inception: {incep[0]} · {when}" if incep else "Since inception: not available"))
                p.row(cols, [f"{r.get('provider') or r['name'].split(' - ')[0]} · {r['name'].split(' - ', 1)[-1]}", r.get("folio") or DASH, dmy(r.get("from_date")),
                             dmy(r.get("to_date")) if r.get("to_date") else "Date not stated", ind(inv, 0), ind(wd, 0), ind(val, 0), (ind(val + wd - inv, 0), TONE(val + wd - inv)),
                             PCT(incep[1]) if incep else DASH], 49, size=15)
            # a total over accounts valued on different (or unknown) dates would blend dates, so its date cell stays blank then
            p.row(cols, ["Total PMS" if not mixed else "Total PMS (accounts have different value dates)", f"{len(pr)} account(s)", "", dmy(ons[0]) if ons and not mixed else "",
                         ind(tc, 0), ind(tw, 0), ind(tv, 0), (ind(tv + tw - tc, 0), TONE(tv + tw - tc)), ""], 49, fill="#edf4ee", size=15, bold=True)
            p.gap(6)
            rep = ymd_iso(c.get("date"))
            off = "".join(f" {r['name'].split(' - ', 1)[-1]} is valued on {_fmt(r['to_date'])}, not on the report date {_fmt(rep)}." for r in pr if r.get("to_date") and rep and r["to_date"] < rep)
            p.note("Each value is stated on its own as-on date; a value is never relabelled as current or as 31 March. XIRR figures are the provider's printed performance columns, not recalculated. " + " | ".join(srcs) + "." + off)
            p.gap()
        files = list(dict.fromkeys(r.get("source_file") or "" for r in rows if _cls(r) == "MF"))
        for cls, title, tot in (("MF", "Mutual Fund Summary", "Total mutual funds"), ("STOCK", "Direct Equity Summary", "Total direct equity")):
            grp = [r for r in rows if _cls(r) == cls]
            if not grp:
                continue
            groups: dict[str, list] = {}
            if cls == "MF" and d.get("mf_split") and len(files) > 1:  # one line per uploaded file, above the total
                for r in grp:
                    f = r.get("source_file") or ""
                    groups.setdefault(str((d.get("mf_labels") or {}).get(f) or f or "Unnamed file")[:120], []).append(r)
            elif cls == "MF" and not d.get("mf_split"):
                for r in grp:
                    groups.setdefault(r.get("investor") or "Mutual funds", []).append(r)
            p.room(32 + 38 + 49 * (len(groups) + 2))
            p.txt(LEFT, p.y, title, 24, False, NAVY, lh=1.35)
            mv = sum(r["value"] for r in grp)
            p.txt(RIGHT - 400, p.y + 4, f"{len(grp)} holdings · {mv / t['value'] * 100:.2f}% of portfolio" if t["value"] else "", 16, False, MUTED, "r", 400)
            p.y += 32
            cols = [(64, 340, "l"), (340, 410, "r"), (410, 620, "r"), (620, 810, "r"), (810, 1000, "r"), (1000, 1190, "r"), (1190, 1320.9, "r"), (1320.9, 1458.8, "r")]  # Withdrawn is as wide as Invested: 8-digit crore values
            p.thead(cols, ["Scheme group", "Holdings", "Invested (₹)", "Withdrawn (₹)", "Current value (₹)", "Gain / (loss) (₹)", "Absolute return", "XIRR since inception"], 38)

            def sums(g):
                inv, val, wd = sum(r["invested"] for r in g), sum(r["value"] for r in g), sum(r.get("div_payout", 0) for r in g)
                return len(g), inv, wd, val, val + wd - inv, ((val + wd) / inv - 1) * 100 if inv else None

            for name, g in groups.items():
                n, inv, wd, val, gain, ab = sums(g)
                p.row(cols, [name, str(n), ind(inv, 0), ind(wd, 0), ind(val, 0), (ind(gain, 0), TONE(gain)), (PCT(ab), TONE(ab)), (DASH, MUTED)], 49, size=17)
            n, inv, wd, val, gain, ab = sums(grp)
            x = (fy.get("since") or {}).get(cls)
            p.row(cols, [tot, str(n), ind(inv, 0), ind(wd, 0), ind(val, 0), (ind(gain, 0), TONE(gain)), (PCT(ab), TONE(ab)), (PCT(x) + (" ^" if x is not None and cls in (fy.get("since_abs") or []) else ""), TONE(x))], 49, fill="#edf4ee", size=17, bold=True)
            dts = sorted({r["nav_date"] for r in grp if r.get("nav_date")})
            p.gap(6)
            p.note(f"NAV as on {_fmt(dts[-1])}" if dts else f"As on {long_date(c.get('date'))}")
            p.gap()
        rep = ymd_iso(c.get("date"))
        off = {}
        for r in rows:
            if r.get("asset_class") != "PMS" and r.get("nav_date") and rep and r["nav_date"] < rep:
                off.setdefault(r["nav_date"], []).append(r["name"][:34])
        if off:
            p.note("NAV date earlier than the report date: " + " • ".join(f"{_fmt(k)}: {', '.join(sorted(set(v)))}" for k, v in sorted(off.items())))
        if fy.get("est"):
            p.note(f"Estimated, not reported: {len(fy['est'])} holding(s) have no dated transactions in the uploaded statements, so each is modelled as one purchase on the date implied by the provider's XIRR. "
                   "Their year-end values use AMFI NAV history; their new investments and the XIRR cells that include them are approximate.")
    if "pms" in keys:
        pr = [r for r in rows if r.get("asset_class") == "PMS"]
        for r in pr:
            p.room(134 + 23)
            y = p.band(134)
            nm = r["name"].split(" - ", 1)
            p.txt(88, y + 20, f"PMS · {nm[-1]}", 16, True, GREEN, w=650)
            p.txt(88, y + 54, r.get("provider") or nm[0], 21, False, NAVY, w=650)
            p.txt(88, y + 94, f"Account {r.get('folio') or DASH} · Inception {_fmt(r.get('from_date'))}", 15, False, MUTED, w=650)
            for x, lb, v, col in ((781, "CONTRIBUTION", "₹" + ind(r["invested"], 0), NAVY), (1061, f"VALUE · {(_fmt(r.get('to_date')) if r.get('to_date') else 'DATE NOT STATED').upper()}", "₹" + ind(r["value"], 0), NAVY), (1341, "PROVIDER IRR · SINCE", PCT(r.get("ann_ret")), GREEN)):
                p.txt(x, y + 20, lb, 13, False, MUTED, w=255)
                p.txt(x, y + 50, v, 23, True, col, w=255)
            p.y = y + 134 + 23
    if "kpi" in keys or "summary" in keys:
        p.room(100)
        p.txt(LEFT, p.y, "Important reporting context", 16, True, NAVY)
        p.y = p.para(LEFT, p.y + 30, RIGHT - LEFT, f"Valuation: {c.get('date')}. Risk metrics use live NAV dated {tf.get('live_nav_date') or DASH}. Figures and source-specific dates are retained; see page {nums.get('notes', '')} for methodology, data gaps and disclosures.", 16, False, MUTED) + 8
        p.txt(LEFT, p.y, f"Fund Horizon · AMFI-registered Mutual Fund Distributor · ARN {c.get('arn') or '345439'}" + (f" · Phone {c['phone']}" if c.get("phone") else ""), 15, False, GREEN)
        p.y += 30
    if prudent_note(p):  # methodology step 1: the footnote goes on every page that includes Prudent figures
        p.room(60)
        p.note(PRUDENT_NOTE)


def dmy(iso: str | None) -> str:
    x = _d(iso)
    return x.strftime("%d-%m-%Y") if x else (iso or DASH)


def ymd_iso(s: str | None) -> str:
    x = _d(s)
    return x.isoformat() if x else ""


def _fmt(iso: str | None) -> str:
    x = _d(iso)
    return f"{x.day:02d} {MONTHS[x.month - 1][:3]} {x.year}" if x else (iso or DASH)


PRUDENT_NOTE = ("Includes Prudent holdings calculated on units currently held. Prudent redemptions and switch-outs are not included in any year, "
                "so these figures are not fully on an all-transactions basis.")


def prudent_note(p: Pages) -> str:
    return (" " + PRUDENT_NOTE) if any(r.get("basis") == "units_held" for r in p.data.get("rows") or []) else ""


def holdings(p: Pages) -> None:
    d = p.data
    t, c = summarize(d), d["client"]
    rows = d["rows"]
    vd = _d(c.get("date"))
    p.rect(LEFT, p.y + 5, 138, 32, "#f3f7f5", r=4)
    p.txt(LEFT, p.y + 14, f"{len(rows)} HOLDINGS", 13, True, GREEN, "c", 138)
    p.txt(216, p.y + 8.5, "Folio-level investment detail", 20, False, "#142d45", lh=1.25)
    p.txt(RIGHT - 500, p.y + 13, f"ALL AMOUNTS IN INR  /  AS AT {(c.get('date') or '').upper()}", 12.5, False, "#5b6c7c", "r", 500, lh=1.25)
    p.y += 56
    X = (65, 109, 641, 825, 963, 1095, 1309, 1413, 1517, 1621)
    cols = [(X[0] + 4, X[1] - 4, "c"), (X[1], X[2], "l"), (X[2], X[3] - 11, "r"), (X[3], X[4] - 11, "r"), (X[4], X[5] - 11, "r"), (X[5], X[6] - 11, "r"),
            (X[6], X[7] - 11, "r"), (X[7], X[8] - 11, "r"), (X[8], X[9] - 11, "r")]
    top = p.y

    def head():
        p.rect(65, p.y, 1556, 29, fill="#142d45")
        for a, b, lb in ((65, 825, "INVESTMENT DETAILS"), (825, 1309, "VALUATION"), (1309, 1621, "ALLOCATION & RETURNS")):
            p.txt(a + 13, p.y + 6, lb, 12, True, "#ffffff")
        p.y += 29
        p.rect(65, p.y, 1556, 38, "#edf2f5")
        p.rect(X[5], p.y, X[6] - X[5], 38, "#e5eee8")
        p.thead(cols, ["#", "Scheme / folio / investment period", "Invested (₹)", "Units / qty", "NAV (₹)", "Market value (₹)", "Weight", "Abs. ret.", "XIRR / ret."], 38, None, x=65, w=1556)

    p.again = head
    head()
    for i, r in enumerate(rows, 1):
        p.room(50 + 60)
        y = p.y
        p.rect(65, y, 1556, 50, "#ffffff" if i % 2 else "#f7f9fa")
        p.rect(X[5], y, X[6] - X[5], 50, "#f4f8f4" if i % 2 else "#edf4ef")
        p.line(65, y + 49, 1556, "#e7edf0")
        per = (r.get("period") or "").split(" · ")[0]
        dur = ymd(_d(r.get("from_date")), vd)
        sub = " · ".join(x for x in (r.get("folio") if r.get("folio") != "-" else "", per, dur, r.get("category") or "") if x)
        p.txt(cols[0][0], y + 14, str(i), 13, False, MUTED, "c", 36)
        p.txt(X[1], y + 4, r["name"] + (f" {r['flag']}" if r.get("flag") else ""), 17, False, NAVY, w=X[2] - X[1] - 8)
        p.txt(X[1], y + 29, sub, 12, False, MUTED, w=X[2] - X[1] - 8)
        for (a, b, al), v, col, bd in ((cols[2], ind(r["invested"]), NAVY, False), (cols[3], ind(r.get("units"), 2), NAVY, False), (cols[4], ind(r.get("nav"), 2), NAVY, False),
                                       (cols[5], ind(r["value"]), NAVY, True), (cols[6], PCT(r.get("weight")), NAVY, False), (cols[7], PCT(r.get("abs_ret")), TONE(r.get("abs_ret")), False),
                                       (cols[8], PCT(r.get("ann_ret")), TONE(r.get("ann_ret")), False)):
            p.txt(a, y + 13, v, 17 if bd else 16, bd, col, al, b - a)
        p.y = y + 50
    p.room(56 + 60)
    y = p.y
    p.rect(65, y, 1556, 56, "#142d45")
    p.rect(X[5], y, X[6] - X[5], 56, "#264d3b")
    p.txt(X[1], y + 16, f"Grand total · {ymd(_d(c.get('inception')), vd)}", 17, False, "#ffffff", w=500)
    xi = d.get("xirr")
    _fy = (d.get("matrices") or {}).get("fy") or {}
    _xi_txt = (f"{_fy['since']['PORTFOLIO']:.2f}% ^"  # sub-one-year: the grand total is the absolute return, marked ^
               if "PORTFOLIO" in (_fy.get("since_abs") or []) and (_fy.get("since") or {}).get("PORTFOLIO") is not None
               else PCT(xi))
    for (a, b, al), v, col in ((cols[2], ind(t["invested"]), "#ffffff"), (cols[5], ind(t["value"]), "#ffffff"), (cols[6], "100.00%", "#ffffff"), (cols[7], PCT(t["abs_ret"]), "#91dbb5"), (cols[8], _xi_txt, "#91dbb5")):
        p.txt(a, y + 15, v, 17, True, col, al, b - a)
    p.y = y + 56 + 18
    p.again = None
    p.note(f"Invested = Investments (A) + Dividend reinvestment (B). For every holding: invested equals investments; dividend reinvestment and dividend payout are ₹{ind(t['div_reinv'] + t['div_payout'])} "
           f"(portfolio totals ₹{ind(t['div_reinv'])} reinvested, ₹{ind(t['div_payout'])} paid out). † Return is absolute for holdings under one year; otherwise XIRR. Values retained from the supplied statements." + prudent_note(p))
    if "exited" not in (getattr(p, "order", None) or []):  # the XIRR report prints exited schemes as their own section (step 10, page 3)
        exited_table(p)


def exited_rows(rows: list[dict[str, Any]], val_iso: str) -> list[dict[str, Any]]:
    """Schemes fully redeemed or switched out (value 0, dated flows): bought, received, gain and the scheme's own XIRR."""
    from app.backoffice.analytics.pms_math import calculate_xirr

    out = []
    for r in rows:
        fl = sorted((str(x)[:10], float(a)) for x, a in (r.get("flows") or []) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(x)[:10]))
        if not fl or float(r.get("value") or 0) > 0.5 or r.get("asset_class") == "PMS":
            continue
        bought, got = sum(a for _, a in fl if a > 0), -sum(a for _, a in fl if a < 0)
        x = calculate_xirr([(d, -a) for d, a in fl], 0.0, val_iso).get("xirr") if bought > 0 and got > 0 else None
        out.append({"name": r["name"], "folio": r.get("folio") or "", "first": fl[0][0], "last": fl[-1][0], "bought": bought, "got": got, "gain": got - bought, "xirr": x})
    return out


def exited_table(p: Pages, title: bool = True) -> None:
    """Schemes fully redeemed or switched out. As its own step 10 section (title=False) the section
    heading already names it, and the section is never left empty: with no exited schemes it says so."""
    vd = _d(p.data["client"].get("date"))
    ex = exited_rows(p.data["rows"], vd.isoformat()) if vd else []
    if not ex:
        if not title:
            p.note("No schemes were fully redeemed or switched out in this period.")
        return
    dmy = lambda x: f"{x[8:10]}-{x[5:7]}-{x[:4]}"  # noqa: E731
    cols = [(74, 700, "l"), (700, 830, "r"), (830, 960, "r"), (960, 1170, "r"), (1170, 1380, "r"), (1380, 1520, "r"), (1520, 1621, "r")]
    p.room(120)
    if title:
        p.txt(LEFT, p.y, "Schemes fully redeemed or switched out", 23, False, NAVY)
        p.y += 43
    head = lambda: p.thead(cols, ["Scheme / folio", "First", "Last", "Bought (₹)", "Received (₹)", "Gain (₹)", "XIRR"], 32, "#f0f3f6", size=13)  # noqa: E731
    head()
    p.again = head
    for i, e in enumerate(ex):
        p.room(40 + 40)
        p.row(cols, [f"{e['name'][:60]} · {e['folio']}", dmy(e["first"]), dmy(e["last"]), ind(e["bought"], 0), ind(e["got"], 0), ind(e["gain"], 0), PCT(None if e["xirr"] is None else e["xirr"] * 100)], 40, fill=BAND if i % 2 else None, size=14)
    p.row(cols, ["Total", "", "", ind(sum(e["bought"] for e in ex), 0), ind(sum(e["got"] for e in ex), 0), ind(sum(e["gain"] for e in ex), 0), ""], 40, fill=TOTAL, size=14, bold=True)
    p.again = None
    p.note("Redeemed and switched-out units are in the transaction ledgers only. A switch-out is counted as money received here and as money bought in the scheme it went into.")


def fy_page(p: Pages) -> None:
    d = p.data
    c, mat = d["client"], d.get("matrices") or {}
    fy = mat.get("fy")
    if not fy:
        return
    yrs, lay = fy["years"], d.get("layout") or {}
    fh = fy.get("header") or {}
    dm = lambda iso: _fmt(iso) if iso else DASH  # noqa: E731
    y = p.band(79)
    for i, (lb, v) in enumerate((("GROUP HEAD", c.get("name") or fh.get("group_head") or DASH), ("FAMILY / CATEGORY", f"{fh.get('family_member') or 'All'} / {fh.get('category') or 'All'}"),
                                 ("INCEPTION / FROM", dm(fy["inception"])), ("TO PERIOD", dm(fy["to"])))):
        p.txt(84 + 382 * i, y + 16, lb, 13, False, MUTED, w=360)
        p.txt(84 + 382 * i, y + 38, v, 18, False, NAVY, w=360)
    p.y = y + 79 + 24
    mk = lambda yy, key: (" §" if key in yy.get("part", []) else (" †" if key in yy["rep"] else "")) + (" ^" if (yy.get("abs") or yy.get("period")) and key == "xirr.PORTFOLIO" else "")  # noqa: E731
    gone = lambda lab, cells: lab.strip() in p.hidden or (lay.get("hide_empty") and all(x in ("", DASH) for x in cells))  # noqa: E731

    def table(title, labels, cols, body, since=None, total=None, w=RIGHT - LEFT, x=LEFT, h=38, size=18):
        p.room(32 + 32 + h * 3)
        p.txt(x, p.y, title, 23, False, NAVY)
        p.y += 43
        p.thead(cols, labels, 32 if size == 18 else 30, "#f0f3f6", x=x, w=w, size=13)
        if since:
            p.row(cols, since, h, fill=TOTAL, size=size, bold=True, x=x, w=w)
        n = 0
        for lab, cells in body:
            if gone(lab, [x if isinstance(x, str) else x[0] for x in cells]):
                continue
            cells2 = [(c_[0], c_[1]) if not isinstance(c_, str) else c_ for c_ in cells]
            p.room(h + 40)
            y0 = p.y
            p.row(cols, [lab] + cells2, h, fill="#f8fafb" if n % 2 == 0 else None, size=size, x=x, w=w)
            for (a, b, _), c_ in zip(cols[1:], cells):
                if not isinstance(c_, str) and len(c_) > 2:
                    p.rect(a, y0, b - a + 10, h, c_[2])
                    p.txt(a, y0 + (h - size * 1.35) / 2, c_[0], size, False, c_[1], "r", b - a)
            n += 1
        if total:
            p.row(cols, total, h, fill=TOTAL, size=size, bold=True, x=x, w=w)

    num = lambda v: DASH if v is None else ind(v, 0)  # noqa: E731
    xc = lambda v: (DASH, MUTED) if v is None else (f"{v:.2f}", GREEN if v >= 0 else RED, None if v >= 0 else PINK)  # noqa: E731
    cols = [(74, 524, "l"), (524, 924, "r"), (934, 1334, "r"), (1344, 1610, "r")]
    pc = lambda yy: (f"{yy['period']['return']:.2f}% · {yy['period']['days']}d period", GREEN if yy["period"]["return"] >= 0 else RED) if yy.get("period") else xc(yy["xirr"]["PORTFOLIO"])  # noqa: E731
    body = [(yy["fy"], [num(yy["value"]) + mk(yy, "value"), num(yy["new"]) if yy["new"] is not None else DASH, pc(yy)]) for yy in yrs]
    # the share in the XIRR cell keeps its § marker
    for (lab, cells), yy in zip(body, yrs):
        if cells[2][0] != DASH:
            cells[2] = (cells[2][0] + mk(yy, "xirr.PORTFOLIO"),) + cells[2][1:]
    since_pf = fy["since"].get("PORTFOLIO")
    since_pf_txt = (f"{since_pf:.2f}" + (" ^" if "PORTFOLIO" in (fy.get("since_abs") or []) else "")) if since_pf is not None else DASH
    table("Financial-year valuation", ["Financial year", "Value as on 31/03 (₹)", "New investments (₹)", "XIRR (%)"], cols, body,
          since=["Since inception", (DASH, NAVY, True), (DASH, NAVY, True), (since_pf_txt, GREEN, True)],
          total=["Net investment", DASH, num(fy["net_new"]) if fy.get("net_new") is not None else num(sum(yy["new"] or 0 for yy in yrs)), DASH])
    p.gap(24)
    from app.report.fy_matrix import CLASS_LABEL, CLASS_ORDER

    def live(vals):  # a column whose every cell is blank or zero is not printed (an all-equity book has no Debt column)
        return any(v not in (None, "", DASH) and not re.fullmatch(r"0(\.0+)?%?", str(v).replace("§", "").replace("†", "").strip()) for v in vals)

    cls = ["PORTFOLIO"] + [g for g in ("MF", "PMS", "STOCK") if any(yy["xirr"].get(g) is not None for yy in yrs) or fy["since"].get(g) is not None]
    lab = {"PORTFOLIO": "Portfolio", "MF": "MF", "PMS": "PMS", "STOCK": "Direct equity"}
    wd = 762
    step = (wd - 276) / len(cls)
    cols2 = [(74, 340, "l")] + [(340 + step * i, 340 + step * (i + 1) - 10, "r") for i in range(len(cls))]
    def cell(yy, g):  # part year: the Modified Dietz period return, marked ^, never an annualised XIRR
        if yy.get("period") and g == "PORTFOLIO":
            ret = yy["period"]["return"]
            mark = " § ^" if "xirr.PORTFOLIO" in (yy.get("part") or []) else " ^"
            return (f"{ret:.2f}%{mark}", GREEN if ret >= 0 else RED)
        if yy["xirr"].get(g) is None or "§" not in mk(yy, f"xirr.{g}"):
            return xc(yy["xirr"].get(g))
        return (f"{yy['xirr'][g]:.2f} §",) + xc(yy["xirr"][g])[1:]
    body2 = [(yy["fy"], [cell(yy, g) for g in cls]) for yy in yrs]
    p.room(43 + 30 + 35 * (len(yrs) + 1))
    yt = p.y
    table("Annualised returns · XIRR (%)", ["Financial year"] + [lab[g] for g in cls], cols2, body2,
          since=["Since inception"] + [((f"{fy['since'][g]:.2f}" if fy["since"].get(g) is not None else DASH) + (" †" if g in fy.get("since_rep", []) else "") + (" ^" if g in (fy.get("since_abs") or []) else ""), GREEN, True) for g in cls], w=wd, size=17, h=35)
    ab = [b for b in CLASS_ORDER if any((yy["alloc"] or {}).get(b) for yy in yrs)] or ["EQUITY"]
    am = lambda yy, b: DASH if not yy["alloc"] or yy["alloc"].get(b) is None else f"{yy['alloc'][b]:.2f}%" + (" §" if "alloc" in yy.get("part", []) else "")  # noqa: E731
    body3 = [(yy["fy"], [am(yy, b) for b in ab]) for yy in yrs]
    ab = [b for i, b in enumerate(ab) if live([r[1][i] for r in body3])] or ab[:1]
    body3 = [(yy["fy"], [am(yy, b) for b in ab]) for yy in yrs]
    y1 = p.y
    p.y = yt  # the allocation table sits beside the XIRR one
    st = (762 - 190) / len(ab)
    table("Asset Allocation Movement", ["Financial year"] + [CLASS_LABEL[b].upper() for b in ab], [(868, 1050, "l")] + [(1050 + st * i, 1050 + st * (i + 1) - 10, "r") for i in range(len(ab))], body3, w=762, x=858, size=17, h=35)
    p.y = max(p.y, y1) + 20
    nt = (("§ Partial portfolio only: " + "; ".join(fy["partial"]) + " could not be valued at the relevant 31 March. ") if fy.get("partial") else "") + \
         ("† Figure reported by the provider FY dashboard, not recomputed. " if any(yy["rep"] for yy in yrs) or fy.get("since_rep") else "") + \
         ("^ Absolute return (period under one year; part years by Modified Dietz). " if any(yy.get("abs") or yy.get("period") for yy in yrs) or fy.get("since_abs") else "") + \
         "The final financial-year row is valued as at the report date, not 31 March. “—” means data unavailable; no history is estimated." + prudent_note(p)
    p.note(nt)
    # net investment vs invested amount: shown whenever redemptions or reinvested dividends make them differ
    t = summarize(d)
    if fy.get("net_new") is not None and abs(t["invested"] - fy["net_new"]) > 1:
        bo, so = [yy.get("bought") for yy in yrs], [yy.get("sold") for yy in yrs]
        rows_ = ([("Purchases and switch-ins (all years)", num(sum(bo))), ("Withdrawals / redemptions (all years)", num(sum(so)))] if all(v is not None for v in bo + so) else []) + \
                [("Net investment (purchases − withdrawals)", num(fy["net_new"])), ("Invested amount (cost of units still held)", num(t["invested"])), ("Difference", num(t["invested"] - fy["net_new"]))]
        p.gap(10)
        p.room(43 + 38 * len(rows_) + 90)
        p.txt(LEFT, p.y, "Net Investment vs Invested Amount", 23, False, NAVY)
        p.y += 43
        for i, (lb, v) in enumerate(rows_):
            p.row([(74, 700, "l"), (700, 1000, "r")], [lb, v], 38, fill=BAND if i % 2 == 0 else None, size=17, bold=i >= len(rows_) - 3, w=940)
        p.gap(10)
        p.note("Invested amount is the cost of the units still held. Net investment is cash put in less cash taken out. "
               "The difference is therefore the gain (or loss) already taken out through redemptions or switches and reinvested, plus any dividends reinvested: those gains sit inside the cost of the units still held, but net investment counts only cash in less cash out. "
               "A switch-in counts as a purchase although no new money came in; only the gain on the switch-out stays behind as extra cost.")
    subs = list(dict.fromkeys(k for yy in yrs for k in (yy.get("alloc_sub") or {})))
    sy = [yy for yy in yrs if yy.get("alloc_sub")]
    if subs and sy:
        p.gap(14)
        p.room(43 + 32 + 38 * 3)
        p.txt(LEFT, p.y, "Allocation by Category", 23, False, NAVY)
        p.y += 43
        w1 = 560
        cc = [(74, w1, "l")] + [(w1 + (1610 - w1) / len(sy) * i, w1 + (1610 - w1) / len(sy) * (i + 1) - 10, "r") for i in range(len(sy))]
        p.thead(cc, ["Category"] + [yy["fy"] for yy in sy], 32, "#f0f3f6", size=13)
        for i, k in enumerate(subs):
            p.room(38 + 40)
            p.row(cc, [k] + [f"{yy['alloc_sub'][k]:.2f}%" if k in yy["alloc_sub"] else DASH for yy in sy], 38, fill="#f8fafb" if i % 2 == 0 else None, size=16)
        p.gap(8)
        p.note("Classes follow the scheme's recorded SEBI category and name; a fund that cannot be placed is listed as Other / Unclassified, never guessed. PMS and direct equity are shown as their own classes.")


def alloc_page(p: Pages) -> None:
    d = p.data
    mat = d.get("matrices") or {}
    asset, cat = mat.get("asset_allocation") or [], mat.get("category_allocation") or []
    if asset:
        p.heading("Asset class summary")
        cols = [(74, 334, "l"), (334, 444, "r"), (444, 734, "r"), (734, 1024, "r"), (1024, 1290, "r"), (1290, 1450, "r"), (1450, 1610, "r")]
        p.thead(cols, ["Asset class", "Schemes", "Invested (₹)", "Current value (₹)", "Gain / (loss) (₹)", "Weight", "Abs. return"], 44, BAND)
        for it in asset:
            p.row(cols, [it["name"], str(it["count"]), ind(it["invested"]), ind(it["value"]), (ind(it["gain"]), TONE(it["gain"])), f"{it['weight']:.2f}%", (PCT(it["abs_ret"]), TONE(it["abs_ret"]))], 50, size=18, rule=BAND)
        p.gap(24)
    if cat:
        n = min(len(cat), 12)
        p.room(40 + 44 + 46 * n)
        y0 = p.y
        p.txt(LEFT, y0, "Current category breakdown", 23, False, NAVY)
        p.y = y0 + 43
        cols = [(74, 254, "l"), (254, 299, "r"), (299, 479, "r"), (479, 659, "r"), (659, 834, "r"), (834, 939, "r"), (939, 1044, "r")]
        p.thead(cols, ["Category", "No.", "Invested (₹)", "Current (₹)", "Gain / loss (₹)", "Weight", "Abs. ret."], 44, BAND, w=990)
        for i, it in enumerate(cat[:n]):
            p.row(cols, [it["name"], str(it["count"]), ind(it["invested"]), ind(it["value"]), (ind(it["gain"]), TONE(it["gain"])), f"{it['weight']:.2f}%", (PCT(it["abs_ret"]), TONE(it["abs_ret"]))], 46, fill=None if i % 2 == 0 else "#f8fafb", size=15, w=990)
        y1 = p.y
        # category weight by year: the FY matrix's own allocation by category (partial years are left out)
        fy = (mat.get("fy") or {}).get("years") or []
        yrs = [yy for yy in fy if yy.get("alloc_sub") and "alloc" not in yy.get("part", [])]
        if yrs:
            p.y = y0
            p.txt(1086, y0, "Category weight by year", 23, False, NAVY)
            p.y += 43
            step = 440 / len(yrs)
            cols2 = [(1096, 1250, "l")] + [(1250 + step * i, 1250 + step * (i + 1) - 10, "r") for i in range(len(yrs))]
            p.thead(cols2, ["Category"] + [yy["fy"].replace("FY ", "") for yy in yrs], 44, BAND, x=1086, w=534)
            short = lambda k: k.split(" · ", 1)[-1]  # noqa: E731
            names = list(dict.fromkeys(short(k) for yy in yrs for k in yy["alloc_sub"]))
            for i, nm in enumerate(names[:n + 2]):
                vals = [f"{sum(v for k, v in yy['alloc_sub'].items() if short(k) == nm):.2f}%" for yy in yrs]
                p.row(cols2, [nm] + vals, 46, fill=None if i % 2 == 0 else "#f8fafb", size=15, x=1086, w=534)
        p.y = max(p.y, y1) + 24
    p.room(110)
    p.txt(LEFT, p.y, "Classification & valuation notes", 18, True, NAVY)
    p.y = p.para(LEFT, p.y + 34, RIGHT - LEFT, "Classes follow each scheme’s recorded SEBI category and name. Unclassified funds are shown as Other / Unclassified, never guessed; PMS and direct equity are separate classes. "
                 "Index, large & mid cap, sectoral / thematic and small cap are equity; liquid is debt; multi asset allocation is hybrid.", 16, False, MUTED, 1.4)
    p.y = p.para(LEFT, p.y + 6, RIGHT - LEFT, "31 March value = units held × AMFI month-end NAV, with units taken lot-by-lot from the supplied statements. The last row uses the report date. First and last partial years show the Modified Dietz period return, marked ^, never an annualised XIRR. "
                 "Missing PMS history is not estimated; § values cover only schemes that could be valued.", 16, False, MUTED, 1.4)
    if (asset or cat) and prudent_note(p):  # methodology step 1: footnote on every page that includes Prudent figures
        p.note(PRUDENT_NOTE)


def charts_page(p: Pages) -> None:
    d = p.data
    mat = d.get("matrices") or {}
    cat, cmp_, tr = (mat.get("category_allocation") or [])[:8], mat.get("compare") or {}, mat.get("monthly_trend") or []
    c = d["client"]
    boxes = ((64, 255), (856, 255), (64, 677), (856, 677))
    for x, y in boxes:
        p.rect(x, y, 764, 398, "#f6f8fa")
    # 1. invested vs current, ₹ crore
    x, y = boxes[0]
    p.txt(x + 24, y + 22, "Invested capital & current value", 22, False, NAVY)
    p.txt(x + 24, y + 61, f"Category-wise · ₹ crore · as at {c.get('date')}", 14, False, MUTED)
    mx = max([it["value"] for it in cat] + [it["invested"] for it in cat] + [1])
    for i, it in enumerate(cat):
        yy = y + 92 + 31 * i
        p.txt(x + 24, yy, it["name"], 15, False, MUTED, w=180)
        p.rect(x + 214, yy + 2, 386 * it["invested"] / mx, 8, "#a9b6c6")
        p.rect(x + 214, yy + 11, 386 * it["value"] / mx, 8, GREEN)
        p.txt(x + 636, yy, _cr(it["value"]), 15, False, NAVY)
    p.rect(x + 194, y + 335, 12, 8, "#a9b6c6")
    p.txt(x + 214, y + 326, "Invested capital", 14, False, MUTED)
    p.rect(x + 414, y + 335, 12, 8, GREEN)
    p.txt(x + 434, y + 326, "Current value", 14, False, MUTED)
    # 2. allocation
    x, y = boxes[1]
    p.txt(x + 24, y + 22, "Portfolio allocation", 22, False, NAVY)
    p.txt(x + 24, y + 61, "Share of total current value · exact weights", 14, False, MUTED)
    for i, it in enumerate(cat):
        yy = y + 93 + 34 * i
        p.txt(x + 24, yy, it["name"], 15, False, MUTED, w=190)
        p.rect(x + 236, yy + 8, 380, 12, "#e6ebef")
        p.rect(x + 236, yy + 8, max(380 * it["weight"] / 100, 2 if it["weight"] else 0), 12, NAVY if "PMS" in it["name"] else GREEN)
        p.txt(x + 644, yy - 1, f"{it['weight']:.2f}%", 17, False, NAVY)
    # 3. portfolio vs Nifty
    x, y = boxes[2]
    p.txt(x + 24, y + 22, "Portfolio & Nifty index returns", 22, False, NAVY)
    p.txt(x + 24, y + 61, "Source same-instalment comparison · % p.a.", 14, False, MUTED)
    bars = [("Your portfolio", cmp_.get("portfolio_xirr") or d.get("xirr"), GREEN), ("Nifty 50", cmp_.get("nifty50_xirr"), "#7ba58d"), ("Nifty 500 TRI", cmp_.get("nifty500_xirr"), "#7ba58d"),
            ("Nifty Midcap 150 TRI", cmp_.get("mid150_xirr"), "#7ba58d"), ("Nifty Smallcap 250 TRI", cmp_.get("small250_xirr"), "#7ba58d")]
    bm = max([abs(v) for _, v, _ in bars if v is not None] + [1])
    for i, (lb, v, col) in enumerate(bars):
        yy = y + 90 + 40 * i
        p.txt(x + 24, yy, lb, 15, False, MUTED, w=200)
        if v is not None:
            p.rect(x + 239, yy + 2, max(324 * abs(v) / bm, 2), 20, col)
        p.txt(x + 624, yy - 1, PCT(v), 17, True, GREEN)
    p.txt(x + 24, y + 320, "Source scopes differ; read the qualification in the benchmark section.", 14, False, MUTED)
    # 4. investment activity
    x, y = boxes[3]
    p.txt(x + 24, y + 22, "Investment activity & cumulative capital", 22, False, NAVY)
    p.txt(x + 24, y + 61, "Gross inflow and cumulative invested · ₹ crore", 14, False, MUTED)
    if tr:
        top = max(m["cum_invested"] for m in tr) / 1e7
        step = 1 if top <= 5 else 2 if top <= 10 else 5 if top <= 25 else 10
        mxv = max(step, -(-top // step) * step)
        x0, x1, y0, y1 = x + 68, x + 730, y + 106, y + 279
        for k in range(int(mxv // step) + 1):
            gy = y1 - (y1 - y0) * k * step / mxv
            p.line(x0, gy, x1 - x0, "#dde3e8")
            p.txt(x + 24, gy - 8, str(int(k * step)), 13, False, MUTED, "r", 36)
        n = len(tr)
        sl = (x1 - x0) / n
        bw = min(sl * 0.32, 14)
        for i, m in enumerate(tr):
            cx = x0 + sl * (i + 0.5)
            g, cu = m["gross_inflow"] / 1e7 / mxv * (y1 - y0), m["cum_invested"] / 1e7 / mxv * (y1 - y0)
            p.rect(cx - bw, y1 - g, bw, g, GREEN)
            p.rect(cx, y1 - cu, bw, cu, NAVY)
            if n <= 14 or i % -(-n // 14) == 0:
                p.txt(cx - 20, y1 + 8, m["month"].replace("'", ""), 10, False, MUTED, "c", 40)
        p.txt(x1 - 40, y0 - 24, f"{tr[-1]['cum_invested'] / 1e7:.2f}", 14, True, NAVY, "r", 40)
    p.rect(x + 69, y + 336, 12, 8, GREEN)
    p.txt(x + 89, y + 327, "Gross inflow", 14, False, MUTED)
    p.rect(x + 294, y + 336, 12, 8, NAVY)
    p.txt(x + 314, y + 327, "Cumulative capital", 14, False, MUTED)
    p.y = 1075


def benchmark_page(p: Pages) -> None:
    d = p.data
    t, c = summarize(d), d["client"]
    cmp_ = (d.get("matrices") or {}).get("compare") or {}
    mr, it = cmp_.get("matrix_rows") or [], cmp_.get("index_totals") or {}
    if not (mr and it):
        return
    pk = cmp_.get("primary_bench_key") or "n500"
    ks = ("n50", "n500", "mid150", "small250")
    nm = ("Nifty 50", "Nifty 500 TRI", "Nifty Midcap 150 TRI", "Nifty Smallcap 250 TRI")
    cols = [(72, 406, "l"), (422, 556, "r"), (572, 652, "r"), (668, 797, "r"), (813, 942, "r"), (958, 1087, "r"), (1103, 1232, "r"), (1248, 1512, "l"), (1528, 1612, "l")]
    labels = ["Fund", "Investment period", "Your return"] + [n + ("*" if k == pk else "") for k, n in zip(ks, nm)] + ["Official SEBI benchmark", "Beaten"]

    def head():
        p.thead(cols, labels, 44, NAVY, "#ffffff")

    def idx(o):
        if not o or o.get("idx") is None:
            return (DASH, MUTED)
        return (f"{o['idx']:.2f}%\n({'+' if (o.get('lead') or 0) >= 0 else ''}{(o.get('lead') or 0):.2f}%)", MUTED)

    head()
    p.again = head
    for i, r in enumerate(mr):
        p.room(46 + 60)
        cells = [r.get("name") or DASH, r.get("period") or DASH, (PCT(r.get("ret")), GREEN, True)] + [idx((r.get("cells") or {}).get(k)) for k in ks] + [r.get("bench_label") or DASH, f"{r.get('beaten', 0)} of 4"]
        p.row(cols, [x if isinstance(x, (tuple, str)) else x for x in cells], 46, fill=BAND if i % 2 else None, size=14)
        p.cv.saveState()
        p.cv.restoreState()
    p.room(46 + 60)
    tot = [("Total portfolio (same instalments)", NAVY, True), (_dur(d), NAVY, True), (PCT(cmp_.get("portfolio_xirr") or d.get("xirr")), GREEN, True)] + \
          [(idx(it.get(k))[0], MUTED, True) for k in ks] + [(cmp_.get("primary_bench_label") or "Nifty 500 TRI", NAVY, True), (f"{cmp_.get('indices_beaten', 0)} of 4", NAVY, True)]
    p.row(cols, tot, 46, fill=TOTAL, size=14, bold=True)
    p.again = None
    p.gap(23)
    p.room(77 + 110)
    y = p.band(77)
    vals = [("MF INVESTED", cmp_.get("total_invested") or t["invested"])] + [("MF CURRENT", cmp_.get("total_value") or t["value"])] + \
           [(lb, (it.get(k) or {}).get("val")) for lb, k in (("NIFTY 50", "n50"), ("NIFTY 500 TRI", "n500"), ("MIDCAP 150", "mid150"), ("SMALLCAP 250", "small250"))]
    for i, (lb, v) in enumerate(vals):
        x = 84 + 255.7 * i
        p.txt(x, y + 15, lb, 12, False, MUTED, w=238)
        p.txt(x, y + 39, "₹" + ind(v, 0) if v else DASH, 18, True, NAVY, w=238)
    p.y = y + 77 + 18
    ahead = float(cmp_.get("ahead_inr_500") or 0)
    p.txt(LEFT, p.y, f"Source result: {cmp_.get('indices_beaten', 0)} of 4 indices beaten · MF equivalent value difference: {'+' if ahead >= 0 else '-'}₹{ind(abs(ahead), 0)} vs Nifty 500", 17, False, GREEN)
    p.y += 30
    p.note("Scope qualification: the source total-return row uses the consolidated return, while equivalent index values cover mutual funds only. These scopes differ; do not treat this as a verified like-for-like consolidated comparison. Parentheses show source-reported return differences.")
    p.note((cmp_.get("benchmark_note") or "") + " Same-instalment comparison invests each dated purchase on its exact purchase date. † Under-one-year returns are absolute.")


def _dur(d) -> str:
    c = d["client"]
    return ymd(_d(c.get("inception")), _d(c.get("date")))


def heatmap_page(p: Pages) -> None:
    d = p.data
    cfm = (d.get("matrices") or {}).get("category_flow_matrix") or {}
    gs = cfm.get("groups") or []
    if not gs:
        return
    p.txt(LEFT, p.y + 4, f"Gross invested capital, unrealised gains and current valuation · {long_date(d['client'].get('date'))}", 18, False, MUTED)
    p.y += 48
    cols = [(74, 360, "l"), (360, 558, "r"), (558, 659, "r"), (659, 819, "r"), (819, 919, "r"), (919, 1104, "r"), (1104, 1204, "r"), (1204, 1304, "r"), (1304, 1484, "r"), (1484, 1610, "r")]

    def head():
        p.thead(cols, ["Category / holdings", "Invested (₹)", "% asset class", "Net gain (₹)", "% of gain", "Market value (₹)", "% portfolio", "No. schemes", "Avg. value (₹)", "Abs. return"], 64, NAVY, "#ffffff")

    head()
    p.again = head
    sg = lambda v: f"({ind(abs(v), 0)})" if v < 0 else ind(v, 0)  # noqa: E731

    def line(label, o, total, pcts):
        h = 76 if len(label) > 30 and total else 51
        p.room(h + 60)
        p.row(cols, [label, ind(o["gross_invested"], 0), pcts[0], (sg(o["net_gain"]), TONE(o["net_gain"])), pcts[1], ind(o["current_value"], 0), pcts[2], str(o["schemes_count"]), ind(o["avg_value"], 0),
                     (f"{o['abs_ret']:+.1f}%", TONE(o["abs_ret"]))], h, fill=TOTAL if total else (BAND if line.i % 2 else None), size=17, bold=total)
        line.i += 1
    line.i = 0
    for g in gs:
        for r in g["rows"]:
            line(r["category"], r, False, (f"{r['gross_share_pct']:.0f}%", f"{r['net_gain_share_pct']:.0f}%", f"{r['portfolio_share_pct']:.0f}%"))
        s = g["subtotal"]
        line(g["total_label"], s, True, ("100%", DASH, DASH))
    gt = cfm.get("grand_total") or {}
    if gt:
        line(gt.get("label") or "Total Portfolio Holdings", {"gross_invested": gt.get("gross_invested") or 0, "net_gain": gt.get("net_gain") or 0, "current_value": gt.get("current_value") or 0,
                                                         "schemes_count": gt.get("schemes_count") or 0, "avg_value": gt.get("avg_value") or 0, "abs_ret": gt.get("abs_ret") or 0}, True, (DASH, DASH, "100%"))
    p.again = None
    p.gap(24)
    p.room(120)
    y = p.band(120)
    p.txt(88, y + 22, "Reading this matrix", 17, True, NAVY)
    p.para(88, y + 55, RIGHT - LEFT - 48, "Percentages and rupee values retain the source report’s rounding. “% asset class” and “% of gain” are category shares within the relevant asset grouping; “% portfolio” uses the full portfolio. "
           "Shaded total rows distinguish equity, hybrid/debt/commodity and PMS subtotals.", 15.5, False, MUTED, 1.5)
    p.y += 120


def cashflow_pages(p: Pages, nums) -> None:
    mat = p.data.get("matrices") or {}
    tr = mat.get("monthly_trend") or []
    if len(tr) >= 2:
        y = p.band(100)
        for i, (lb, v, sz) in enumerate((("CUMULATIVE INVESTED", "₹" + ind(tr[-1]["cum_invested"], 0), 27), ("ACTIVE SCHEMES · FINAL PERIOD", str(tr[-1]["active_holdings"]), 27),
                                         ("REDEMPTIONS · SHOWN PERIODS", str(sum(m["outflow_count"] for m in tr)), 27))):
            p.txt(88 + 507 * i, y + 22, lb, 13, False, MUTED, w=480)
            p.txt(88 + 507 * i, y + 48, v, sz, True, NAVY)
        p.y = y + 100 + 24
        cols = [(74, 200, "l"), (200, 309, "r"), (309, 454, "r"), (454, 579, "r"), (579, 714, "r"), (714, 959, "r"), (959, 1184, "r"), (1184, 1314, "r"), (1314, 1444, "r"), (1444, 1610, "r")]

        def head():
            p.thead(cols, ["Month", "Active schemes", "Purchases / SIPs", "Redemptions", "Net additions", "Cumulative invested (₹)", "Gross inflow (₹)", "Inflow %", "Outflow %", "Net addition %"], 40, NAVY, "#ffffff")
        head()
        p.again = head
        for i, m in enumerate(tr):
            p.room(46 + 40)
            p.row(cols, [m["month"], str(m["active_holdings"]), str(m["inflow_count"]), str(m["outflow_count"]), str(m["net_count"]), ind(m["cum_invested"], 0), ind(m["gross_inflow"], 0),
                         f"{m['inflow_pct']:.1f}%", f"{m['outflow_pct']:.1f}%", f"{m['net_addition_pct']:+.1f}%"], 46, fill=BAND if i % 2 else None, size=17)
        p.again = None
        p.gap(18)
        p.note("Activity counts and capital flows are shown for the periods present in the source report. Percentages refer to portfolio capital; original rounding is retained.")
    hm = mat.get("category_monthly_heatmap") or {}
    months, hrows = hm.get("months") or [], hm.get("rows") or []
    if len(months) >= 2 and hrows:
        p.new_page(p.nxt(), "Monthly category inflows")
        p.txt(LEFT, p.y + 4, "Gross inflow by month and category · ₹ · source heatmap reoriented for easier reading", 18, False, MUTED)
        p.y += 48
        cats = [r["category"] for r in hrows]
        step = (1610 - 234 - 150) / len(cats)
        cols = [(74, 234, "l")] + [(234 + step * i, 234 + step * (i + 1) - 6, "r") for i in range(len(cats))] + [(1470, 1610, "r")]

        def head2():
            p.thead(cols, ["Month"] + cats + ["Total (₹)"], 38, NAVY, "#ffffff")
        head2()
        p.again = head2
        for i, mo in enumerate(months):
            p.room(44 + 40)
            cells = [mo] + [(ind(v, 0) if (v := float((r.get("cells") or {}).get(mo) or 0)) else DASH, NAVY if v else MUTED) for r in hrows]
            p.row(cols, cells + [ind(sum(float((r.get("cells") or {}).get(mo) or 0) for r in hrows), 0)], 44, fill=BAND if i % 2 else None, size=16)
        p.room(44 + 40)
        p.row(cols, ["Total inflows"] + [ind(r.get("total") or 0, 0) for r in hrows] + [ind(hm.get("grand_total") or 0, 0)], 44, fill=TOTAL, size=16, bold=True)
        p.again = None
        p.gap(24)
        p.room(120)
        y = p.band(120)
        p.txt(88, y + 22, "Source coverage & reconciliation", 17, True, NAVY)
        fm = lambda m: re.sub(r"([A-Za-z]{3})[’']?(\d{2})", lambda x: f"{x[1]} 20{x[2]}", m or "")  # noqa: E731  Jul’22 -> Jul 2022
        extra = f" The period activity matrix also includes {fm(tr[0]['month'])} inflow of ₹{ind(tr[0]['gross_inflow'], 0)} and shows cumulative invested capital of ₹{ind(tr[-1]['cum_invested'], 0)}. Both source totals are preserved." if tr and tr[0]["month"] != months[0] else ""
        p.para(88, y + 55, RIGHT - LEFT - 48, f"The source category-inflow matrix begins in {fm(months[0])} and totals ₹{ind(hm.get('grand_total') or 0, 0)}.{extra} Dashes denote no displayed inflow.", 15.5, False, MUTED, 1.5)
        p.y += 120


SIG = {"Buy": GREEN, "Sell": RED, "Hold": NAVY, "Needs review": AMBER}


def risk_page(p: Pages) -> None:
    mat = p.data.get("matrices") or {}
    rows = mat.get("risk_matrix") or []
    if not rows:
        return
    y = p.band(62)
    p.txt(88, y + 16, "Fund Horizon quality, capture ratios & drawdown", 22, False, NAVY, lh=1.25)
    p.txt(RIGHT - 700, y + 22, f"LIVE NAV DATE · {(((mat.get('timeframe') or {}).get('live_nav_date')) or DASH).upper()} · ALL SCHEMES", 13, True, GREEN, "r", 672)
    p.y = y + 62 + 24
    cols = [(74, 454, "l"), (464, 704, "l"), (704, 804, "r"), (804, 904, "r"), (904, 1004, "r"), (1004, 1104, "r"), (1104, 1204, "r"), (1204, 1304, "r"), (1304, 1404, "r"), (1404, 1494, "r"), (1494, 1610, "r")]

    def head():
        p.thead(cols, ["Scheme", "Category", "Value (₹)", "3Y CAGR", "Up capture\n(3Y)", "Down\ncapture (3Y)", "Capture ratio", "Max fall (3Y)", "Max fall (all)", "FH score", "FH signal"], 56, NAVY, "#ffffff")
    head()
    p.again = head
    f = lambda v, s: (DASH, MUTED) if v is None else s  # noqa: E731
    for i, r in enumerate(rows):
        sig = r.get("fh_signal") or ("Needs review" if r.get("fh_score") is None else DASH)
        two = len(r["name"]) > 46
        p.room(64 + 40 if two else 42 + 40)
        p.row(cols, [r["name"] + (" ★" if r.get("recommended") else ""), r.get("category") or DASH, ind(r.get("value"), 0), f(r.get("cagr_3y"), (PCT(r.get("cagr_3y")), GREEN)),
                     f(r.get("cap_up_3y"), f"{r.get('cap_up_3y') or 0:.0f}%"), f(r.get("cap_down_3y"), f"{r.get('cap_down_3y') or 0:.0f}%"), f(r.get("cap_ratio_3y"), f"{r.get('cap_ratio_3y') or 0:.2f}"),
                     f(r.get("max_dd_3y"), (f"{r.get('max_dd_3y') or 0:.1f}%", RED)), f(r.get("max_dd_all"), (f"{r.get('max_dd_all') or 0:.1f}%", RED)), f(r.get("fh_score"), f"{r.get('fh_score') or 0:.1f}"),
                     (sig.replace("Needs review", "Needs\nreview"), SIG.get(sig, MUTED), True)], 64 if two else 42, fill=BAND if i % 2 else None, size=15)
    p.again = None
    p.gap(24)
    p.note("Signals and FH scores are reproduced from the supplied report, not newly assessed. “Needs review” indicates insufficient data for the source scoring minimum. Dashes mean unavailable data. "
           f"Live NAV metrics are dated {((mat.get('timeframe') or {}).get('live_nav_date')) or DASH}; the statement valuation date remains {p.data['client'].get('date')}.")


def stress_page(p: Pages) -> None:
    d = p.data
    mat = d.get("matrices") or {}
    sr, recs = mat.get("stress_test") or [], mat.get("recommendations") or []
    if not (sr or recs):
        return
    rows = d["rows"]
    mfv = sum(r["value"] for r in rows if r.get("asset_class") != "PMS")
    other = sum(r["value"] for r in rows if r.get("asset_class") == "PMS")
    tot = sum(r["value"] for r in rows)
    y = p.band(110)
    p.txt(88, y + 20, "MUTUAL FUNDS ONLY", 13, True, GREEN)
    p.txt(88, y + 46, "₹" + ind(mfv), 27, True, NAVY)
    if other:
        p.txt(848, y + 20, "PMS / DIRECT EQUITY EXCLUDED", 13, False, MUTED)
        p.txt(848, y + 46, f"₹{ind(other, 0)} · {other / tot * 100:.1f}% of portfolio", 24, False, NAVY)
    p.y = y + 110 + 30
    top = p.y
    p.txt(LEFT, top, "Market stress scenarios", 23, False, NAVY)
    p.txt(996, top, "Portfolio observations", 23, False, NAVY)
    p.y = top + 43
    cols = [(74, 504, "l"), (514, 604, "l"), (604, 814, "r"), (814, 954, "r")]
    p.thead(cols, ["Market stress scenario", "Covered", "Est. impact (₹)", "Impact (%)"], 56, NAVY, "#ffffff", w=900)
    for i, s in enumerate(sr):
        y0 = p.y
        p.row(cols, ["", s["covered"], "", ""], 86, fill=BAND if i % 2 else None, size=16, w=900)
        p.para(74, y0 + (86 - p.pheight(430, s["scenario"], 16)) / 2, 430, s["scenario"], 16, False, NAVY)
        p.rect(604, y0 + 31, 360, 24, PINK)
        p.txt(604, y0 + 31, s["change_inr"], 16, False, RED, "r", 210)
        p.txt(814, y0 + 31, s["change_pct"], 16, False, RED, "r", 140)
    yb = p.y
    p.y = top + 43 + 20
    for r in recs[:5]:
        p.txt(996, p.y, r["title"], 17, True, NAVY)
        p.y = p.para(996, p.y + 30, 624, r["body"], 15.5, False, MUTED, 1.45) + 18
    p.y = max(p.y, yb) + 16
    p.note("Scope & interpretation: PMS and direct equity have no NAV history in the source and are not stressed. Impact percentages are on mutual-fund value. These scenarios and observations are reproduced from the supplied report; they are not forecasts or newly issued recommendations.")


NOTE_METHOD = ("1. Contribution is invested capital; withdrawals are shown separately as money returned. Profit = value + withdrawal − contribution.\n"
               "2. PMS values remain on their stated as-on date. Provider performance is reproduced, not recalculated; the as-on-date figure is the first printed period (1 month). "
               "Provider since-inception IRR is not annualised under one year.\n"
               "3. Portfolio XIRR places PMS contributions on inception because factsheets provide no dated contributions. † Return is absolute under one year and XIRR for one year or longer.")


def _kb(n: int) -> str:
    return f"{n / 1024:.1f} KB"


def notes_page(p: Pages, keys) -> None:
    from app.config.disclosures import ARN, FIRM

    d = p.data
    fy = (d.get("matrices") or {}).get("fy") or {}
    if "factsheets" in keys:
        for fs in d.get("factsheets") or []:
            it = {i["label"]: i["value"] for i in fs.get("items") or []}
            val = lambda pre: next((v for k, v in it.items() if k.startswith(pre)), DASH)  # noqa: E731
            pr = next((r for r in d["rows"] if r.get("asset_class") == "PMS" and (r.get("folio") or "") and fs["source"].split(" - ")[0][:12] in (r.get("provider") or r["name"])), None)
            p.room(144 + 22 + 139)
            y = p.band(144)
            p.txt(88, y + 20, fs["source"].replace(" - ", " · "), 23, False, NAVY, w=1000)
            p.txt(1000, y + 24, f"{pr.get('folio') + ' · ' if pr and pr.get('folio') else ''}Inception {_fmt(it.get('Inception Date'))}", 16, False, MUTED, "r", 596)
            vlab = next((k for k in it if k.startswith("Portfolio Value")), "Portfolio Value")
            on = re.search(r"as on ([\d-]+)", vlab)
            for i, (lb, v, col) in enumerate((("CONTRIBUTION", val("Contribution"), NAVY), ("WITHDRAWAL", val("Withdrawal"), NAVY), ("PROFIT / (LOSS)", val("Profit"), GREEN),
                                              (f"VALUE · {_fmt(on[1]).upper() if on else ''}".rstrip(" ·"), val("Portfolio Value"), NAVY))):
                p.txt(88 + 379.5 * i, y + 65, lb, 13, False, MUTED, w=360)
                p.txt(88 + 379.5 * i, y + 88, v.replace("₹ ", "₹"), 27, True, col, w=360)
            p.y = y + 144 + 22
            per = [(k, [(a, b) for a, b in re.findall(r"(\w+)\s+(-?[\d.]+%)", v)]) for k, v in it.items() if "(IRR)" in k]
            if per and per[0][1]:
                cols = [(64, 524, "l")] + [(544 + 269 * i, 793 + 269 * i, "r") for i in range(4)]
                p.thead(cols, ["Provider performance · IRR", "1 month", "3 months", "1 year", "Since inception"], 43, NAVY, "#ffffff", size=14)
                for j, (k, vals) in enumerate(per):
                    cells = [(k.replace(" returns (IRR)", "").replace("Portfolio returns", "Portfolio").strip(), NAVY, j == 0)] + [(b, GREEN, j == 0) for _, b in vals[:4]]
                    p.row(cols, cells, 48, fill=TOTAL if j == 0 else (BAND if j % 2 == 0 else None), size=18)
                p.gap(22)
    if "notes" in keys:
        p.room(178)
        y = p.y
        p.txt(LEFT, y, "Reporting methodology", 21, False, NAVY)
        a = p.para(LEFT, y + 38, 762, NOTE_METHOD, 15, False, MUTED)
        p.txt(858, y, "Notes & regulatory disclosures", 21, False, NAVY)
        b = p.para(858, y + 38, 762, f"This report is strictly private and confidential, only for clients of {FIRM}. The source states the information is correct to the best of its knowledge.\n\n"
                   f"{FIRM} is an AMFI-registered Mutual Fund Distributor, {ARN}. It is an execution-only distributor and is not a SEBI-registered investment adviser.\n\n"
                   "Investments in Mutual Funds are subject to Market Risks. Read all scheme related documents carefully.", 15, False, MUTED)
        p.y = max(a, b) + 22
        by: dict[str, list[str]] = {}
        for yr in fy.get("years", []):
            for g in yr.get("gaps", []):
                by.setdefault(g, []).append(yr["fy"])
        if by:
            rng = lambda ys: ys[0] if len(ys) == 1 else f"{ys[0]} to {ys[-1]} ({len(ys)} years)"  # noqa: E731
            gap = " ".join(f"{rng(ys)}: {g}." for g, ys in by.items()) + " Missing cells are not estimated."
            h = 59 + p.pheight(1516, gap, 14)
            p.room(h + 22)
            y = p.band(h, "#f5f1e8")
            p.txt(84, y + 15, "Data gaps requiring investigation", 16, True, "#715a2d")
            p.para(84, y + 42, 1516, gap, 14, False, MUTED)
            p.y = y + h + 22
    if "annex" in keys and d.get("attach_statements", True) and d.get("source_files"):
        p.room(30 + 26 * len(d["source_files"]))
        p.txt(LEFT, p.y, "Attached source statements · original content retained", 18, True, NAVY)
        p.y += 31
        for i, sf in enumerate(d["source_files"], 1):
            rg = p.ranges.get(str(sf.get("id")))
            pp = f"  /  pp. {rg[0]}–{rg[1]}" if rg and rg[0] != rg[1] else f"  /  p. {rg[0]}" if rg else ""
            p.txt(LEFT, p.y, f"S{i}{pp}  ·  {sf.get('name')}  ·  {_kb(int(sf.get('size') or 0))}  ·  SHA-256 {_sha(sf)}", 14, False, MUTED, w=RIGHT - LEFT)
            p.y += 26


def transactions_pages(p: Pages) -> None:
    from app.report.fy_matrix import _fy_key, fy_of

    d = p.data
    iso = lambda x: bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(x)))  # noqa: E731
    dmy = lambda x: f"{x[8:10]}-{x[5:7]}-{x[:4]}"  # noqa: E731
    key = lambda x: _fy_key(fy_of(x))  # noqa: E731
    sel = d.get("txn_years")
    allfl = sorted((str(x)[:10], float(a)) for r in d["rows"] for x, a in (r.get("flows") or []) if iso(str(x)[:10]))
    yrs = sorted({key(x) for x, _ in allfl})
    shown = [y for y in yrs if sel is None or y in sel]
    p.txt(LEFT, p.y + 4, f"{'All years' if sel is None else 'FY ' + ', '.join(shown) if shown else 'No year selected'}" + (f" · statement history FY {yrs[0]} to {yrs[-1]}" if yrs else ""), 18, False, MUTED)
    p.y += 48
    cols = [(74, 300, "l"), (300, 760, "l"), (760, 1000, "r")]
    none = []
    for r in d["rows"]:
        fl = sorted((str(x)[:10], float(a)) for x, a in (r.get("flows") or []) if iso(str(x)[:10]))
        if not fl:
            none.append(r["name"])
            continue
        inc = [(x, a) for x, a in fl if sel is None or key(x) in sel]
        rest = [f for f in fl if f not in inc]
        buys, net = sum(a for _, a in fl if a > 0), sum(a for _, a in fl)
        inv, sells = float(r.get("invested") or 0), 0.0
        sells = buys - net
        ok = abs(inv - buys) <= 1 or abs(inv - net) <= 1
        if sells > 1:  # with redemptions the statement's invested is the cost of units still held, not derivable from amounts alone
            ok, rec = True, (f"Includes redemptions of ₹{ind(sells, 0)}: the statement's invested ₹{ind(inv, 0)} is the cost of units still held, so it is not tied to the ₹{ind(buys, 0)} purchased here; verify against the source statement")
        else:
            rec = "Reconciles to the statement's invested amount" if ok else f"DOES NOT RECONCILE: statement invested ₹{ind(inv, 0)} vs transactions ₹{ind(buys, 0)} purchased (difference ₹{ind(inv - buys, 0)}); check the source"
        ctx = (f"Not shown (outside the selected years): {len(rest)} transactions, net ₹{ind(sum(a for _, a in rest), 0)}. " if rest else "") + rec
        p.room(30 + p.pheight(RIGHT - LEFT, ctx, 14) + 38 + 34 * 2)
        p.txt(LEFT, p.y, f"{r['name']} · folio {r.get('folio') or DASH}", 17, True, NAVY, w=RIGHT - LEFT)
        p.y = p.para(LEFT, p.y + 28, RIGHT - LEFT, ctx, 14, False, GREEN if ok else RED) + 6
        head = lambda: p.thead(cols, ["Date", "Type", "Amount (₹)"], 34, NAVY, "#ffffff", size=14)  # noqa: E731
        head()
        p.again = head
        for i, (x, a) in enumerate(inc):
            p.room(34 + 34)
            p.row(cols, [dmy(x), "Purchase" if a > 0 else "Redemption / withdrawal", ind(a, 0)], 34, fill=BAND if i % 2 else None, size=15)
        p.row(cols, ["Total shown", f"{len(inc)} transactions", ind(sum(a for _, a in inc), 0)], 36, fill=TOTAL, size=15, bold=True)
        p.again = None
        p.gap(26)
    if none:
        p.note("No dated transactions in the uploaded statements for: " + "; ".join(none[:12]) + ("…" if len(none) > 12 else ""))


def _sha(sf: dict) -> str:
    """Full 64-character SHA-256 of the stored source file (the id is only its 24-character prefix)."""
    from app.report import client_report as cr

    loaded = cr.load_statement_blob(str(sf.get("id") or ""))
    return hashlib.sha256(loaded[1]).hexdigest() if loaded else str(sf.get("id"))


def annex_pages(p: Pages) -> None:
    from app.report import client_report as cr

    seen: set[str] = set()
    for i, sf in enumerate(p.data.get("source_files") or [], 1):
        fid = str(sf.get("id") or "")
        loaded = cr.load_statement_blob(fid) if fid and fid not in seen else None
        seen.add(fid)
        if not loaded:
            continue
        name, raw, pw = loaded
        first = p.n + 1
        jpegs: list = []
        total = 0
        if cr.is_pdf(name, raw):
            try:
                jpegs, total = cr._annex_jpegs(fid, name, raw, pw)
            except Exception:  # noqa: BLE001 - an unreadable PDF falls back to its text
                jpegs = []
        elif cr.is_image(name, raw):
            try:
                from PIL import Image

                with Image.open(io.BytesIO(raw)) as im:
                    rgb = im.convert("RGB")
                    b = io.BytesIO()
                    rgb.save(b, "JPEG", quality=88)
                    jpegs, total = [(b.getvalue(), *rgb.size)], 1
            except Exception:  # noqa: BLE001
                jpegs = []
        if jpegs and len(jpegs) != total:  # G21: never a partial embed
            from app.report.gates import GateFailure

            raise GateFailure([{"gate": "G21", "message": f"{name}: {len(jpegs)} of {total} source pages embedded", "row": name, "expected": total, "actual": len(jpegs)}])
        title = ("Source statement", name)
        if jpegs:
            for k, (jpg, w, h) in enumerate(jpegs, 1):
                p.new_page(f"S{i}", *title)
                p.txt(LEFT, p.y, f"Original uploaded file · page {k} of {total} · {_kb(len(raw))}" + (f" · first {len(jpegs)} pages shown" if total > len(jpegs) else ""), 14, False, MUTED)
                bw, bh = RIGHT - LEFT, p.bot - p.y - 34
                sc = min(bw / w, bh / h)
                p.raw = True
                p.cv.drawImage(ImageReader(io.BytesIO(jpg)), (LEFT + (bw - w * sc) / 2) * S, (H - p.y - 34 - h * sc) * S, w * sc * S, h * sc * S)
                p.raw = False
        else:  # spreadsheet / text: a transcript, one line per row (shortcut: first 90 rows, full file stays in the original)
            lines: list[str] = []
            try:
                from app.backoffice import portfolio_screen

                tbl = portfolio_screen.read_table_rows(name, raw)
                lines = [" | ".join(str(c) for c in r[:12] if c is not None and str(c).strip()) for r in (tbl[0] if tbl and tbl[0] else [])]
            except Exception:  # noqa: BLE001
                pass
            if not any(lines):
                try:
                    lines = (cr.extract_text(name, raw) or "").splitlines()
                except Exception:  # noqa: BLE001
                    lines = []
            lines = [ln[:200] for ln in lines if ln.strip()][:90] or [f"Attached statement: {name}"]
            p.new_page(f"S{i}", *title)
            p.txt(LEFT, p.y, f"Statement transcript · {_kb(len(raw))}", 14, False, MUTED)
            p.y += 34
            for ln in lines:
                p.room(26)
                p.txt(LEFT, p.y, ln, 13, False, NAVY, w=RIGHT - LEFT)
                p.y += 24
        p.new_ranges[fid] = (first, p.n)


MISSING_INPUT = {  # named reason printed when a section has no data (never an unexplained gap)
    "fy": "Dated cash flows and 31 March NAV history were not available.", "alloc": "Scheme categories could not be resolved.",
    "charts": "There are no holdings to chart.", "benchmark": "Index total-return history or fund NAV history was not supplied, so no same-instalment comparison is shown.",
    "heatmap": "Dated cash flows by category were not available.", "cashflow": "Fewer than two months of dated cash flows were available.",
    "risk": "Live fund risk metrics were not available for these schemes.", "stress": "Fund NAV history for the stress windows was not available, so no scenario is shown.",
}


def _has(d: dict, k: str) -> bool:
    m = d.get("matrices") or {}
    return {"fy": bool(m.get("fy")), "alloc": bool(m.get("asset_allocation") or m.get("category_allocation")), "charts": bool(d["rows"]),
            "benchmark": bool((m.get("compare") or {}).get("matrix_rows") and (m.get("compare") or {}).get("index_totals")),
            "heatmap": bool((m.get("category_flow_matrix") or {}).get("groups")), "cashflow": bool(len(m.get("monthly_trend") or []) >= 2 or (m.get("category_monthly_heatmap") or {}).get("rows")),
            "risk": bool(m.get("risk_matrix")), "stress": bool(m.get("stress_test") or m.get("recommendations")),
            "exited": True}.get(k, True)  # exited is always present: with no exited schemes the section says so


def _pass(data: dict[str, Any], order: list[str], total: int | None, ranges: dict) -> tuple[bytes, int, dict, dict]:
    names = {r.get("investor") for r in data["rows"] if r.get("investor")} - {(data.get("client") or {}).get("name")}
    if names and not data.get("family"):
        data["family"] = ", ".join(sorted(names))  # shown as "Family member" on the covers
    p = Pages(data, total)
    p.ranges, p.new_ranges, nums = ranges, {}, {}
    p.order = list(order)  # holdings() reads this: it skips its inline exited table when "exited" is its own section
    p.covers(True)
    done: set[str] = set()
    spans: dict[str, Any] = {}
    for k in order:
        g = next(((gk, t, ks) for gk, t, ks in GROUPS if k in ks), None)
        if not g or g[0] in done:
            continue
        gk, title, ks = g
        done.add(gk)
        keys = [x for x in order if x in ks]
        missing = gk != "transactions" and not _has(data, gk)
        p.section(p.nxt(), title, "CONSOLIDATED & FOLIO WISE" if gk == "overview" else "PORTFOLIO VALUATION REPORT")
        nums[gk] = f"{p.sec:02d}"
        first = p.n
        if missing:  # G18: a section is never silently omitted; it is printed with the named missing input
            p.y = p.para(LEFT, p.y + 30, RIGHT - LEFT, f"{title}: not available. {MISSING_INPUT.get(gk, 'The data this section needs was not supplied.')}", 16, False, MUTED) + 8
            continue
        p.data.setdefault("_spans", {})[gk] = [p.n, p.n]
        {"overview": lambda: overview(p, keys, nums), "holdings": lambda: holdings(p), "fy": lambda: fy_page(p), "alloc": lambda: alloc_page(p), "charts": lambda: charts_page(p),
         "benchmark": lambda: benchmark_page(p), "heatmap": lambda: heatmap_page(p), "cashflow": lambda: cashflow_pages(p, nums), "risk": lambda: risk_page(p), "stress": lambda: stress_page(p),
         "exited": lambda: exited_table(p, title=False),
         "notes": lambda: notes_page(p, keys + (["annex"] if "annex" in order else [])), "transactions": lambda: transactions_pages(p)}[gk]()
        p.data["_spans"][gk][1] = p.n
        spans[gk] = {"t": title, "k": keys, "p": [first + 1, p.n + 1]}
    if "annex" in order and data.get("attach_statements", True):
        annex_pages(p)
    p.covers(False)
    p.cv.setKeywords(json.dumps(spans))  # section -> keys + physical pages; the preview draws its tick/cross chips from this
    p.cv.save()
    return p.buf.getvalue(), p.n, p.new_ranges, nums


def build(data: dict[str, Any], order: list[str]) -> bytes:
    """Two passes: the first learns the page total and the annex page ranges, the second prints them."""
    _, n, ranges, _ = _pass(data, order, None, {})
    out, _n, _r, nums = _pass(data, order, n, ranges)
    want = {gk for gk, _t, ks in GROUPS if any(k in ks for k in order)} - {"annex"}
    if lost := sorted(want - set(nums) - {"transactions"}):  # G18: every requested section is present, with values or a named reason
        from app.report.gates import GateFailure

        raise GateFailure([{"gate": "G18", "message": f"section {g} is missing from the report", "row": "", "expected": "present", "actual": "absent"} for g in lost])
    spans = data.pop("_spans", {}).get("holdings")
    if spans:  # G13 structural: every holding row is complete in the rendered PDF
        from app.report.gates import GateFailure, pdf_row_failures

        if bad := pdf_row_failures(out, tuple(spans), data["rows"]):
            raise GateFailure(bad)
    return out

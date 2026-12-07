from __future__ import annotations
"""Multiple Schemes Overlap report (A4 landscape), laid out like the Advisorkhoj report: letterhead, colour-banded pairwise matrix,
range legend, common-stock holdings table (paginated), disclaimer page. Google Sans only. Positions are in points from the top-left."""

import io
import textwrap
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas
from reportlab.platypus import Frame, Paragraph

from app.report.fmt import xml_escape
from app.report.fonts import BODY_FONT as R, BOLD_FONT as B

W, H = landscape(A4)
LOGO = Path(__file__).resolve().parent / "assets" / "fund-horizon-logo.png"
X0, X1 = 45.0, 797.0
BLUE, EDGE, RULE, NAVY, GREY = "#415D8D", "#5783AD", "#DEE2E6", "#183883", "#666666"
FS, ROW, LINE = 8.2, 22.5, 15.5
BOTTOM = 575.0
NAME_W = 192.0
DISCLAIMER = [
    "<b>Disclaimer :</b> We have gathered all the data, information, statistics from the sources believed to be highly reliable and true. All necessary precautions have been taken to avoid any error, lapse or insufficiency; however, no representations or warranties are made (express or implied) as to the reliability, accuracy or completeness of such information. We cannot be held liable for any loss arising directly or indirectly from the use of, or any action taken in on, any information appearing herein. The user is advised to verify the contents of the report independently. It is not an Investment recommendation or personal financial, Investment or professional advice and should not be treated as such.",
    "The Risk Level of any of the schemes must always be commensurate with the risk profile, Investment objective or financial goals of the investor concerned. Therefore, the Investors should assess their risk profile before making any Investment decision and consider the asset allocation accordingly.<br/>Returns less than 1 year are in absolute (%) and greater than 1 year are compounded annualised (CAGR %). SIP returns are shown in XIRR (%).",
    "<font size=8><b>Mutual Fund Investments are subject to market risks, read all scheme related documents carefully.</b></font> Past performance may or may not be sustained in the future. Investors should consult with their Mutual Fund Distributor or Financial Advisor before investing.",
]


def num(v: Any) -> str:
    """Python-style number text, as the reference shows it: 22.9, 0.0, 1.26."""
    return "-" if v is None else (f"{float(v):.1f}" if float(v).is_integer() else str(round(float(v), 2)))


def band(v: float, bands: list[dict]) -> str:
    return next(b["color"] for b in bands if b["max"] is None or v <= b["max"])


class _Pen:
    def __init__(self, c: canvas.Canvas) -> None:
        self.c = c

    def text(self, s: str, x: float, bottom: float, size: float = FS, font: str = R, color: str = "#000000", align: str = "l") -> None:
        c = self.c
        c.setFont(font, size)
        c.setFillColor(HexColor(color))
        y = H - (bottom - size * 0.21)
        if "≤" in s:  # Google Sans has no ≤ glyph: draw "<" with a bar under it
            w, w1 = stringWidth(s, font, size), stringWidth("<", font, size)
            x0 = x - w / 2 if align == "c" else x
            c.setStrokeColor(HexColor(color))
            c.setLineWidth(0.5)
            c.line(x0, y - 1.6, x0 + w1, y - 1.6)
            s = s.replace("≤", "<")
        {"l": c.drawString, "r": c.drawRightString, "c": c.drawCentredString}[align](x, y, s)

    def line(self, x0: float, y0: float, x1: float, y1: float, color: str = "#000000", w: float = 0.75, dotted: bool = False) -> None:
        c = self.c
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(w)
        c.setLineCap(1 if dotted else 0)
        c.setDash([0, 1.87] if dotted else [])
        c.line(x0, H - y0, x1, H - y1)
        c.setDash([])
        c.setLineCap(0)

    def rect(self, x0: float, y0: float, x1: float, y1: float, color: str) -> None:
        self.c.setFillColor(HexColor(color))
        self.c.rect(x0, H - y1, x1 - x0, y1 - y0, stroke=0, fill=1)


def _letterhead(p: _Pen, first: bool, title: str, report_date: str) -> None:
    if first:
        p.text("FUND HORIZON", 45.8, 18.6, 12, B)
        for s, b in (("AMFI Registered Mutual Fund Distributor (ARN-345439)", 31.6), ("Flat No - 502. 5th Floor,Whispering Palms, Welfare CHSL,", 54.9),
                     ("Plot No-33, Sector-12, Kharghar,Navi Mumbai,Raigad - 410210", 66.9), ("Phone: 9076325077 | Email: support@fundhorizon.in", 78.9)):
            p.text(s, 45.8, b, 7.5)
        p.text("www.fundhorizon.in", 797.0, 91.6, 7.5, R, "#0000EE", "r")
        if LOGO.exists():
            p.c.drawImage(str(LOGO), 719, H - 78, 75, 75, mask="auto")
        p.rect(X0, 100.9, X1, 102.1, "#000000")
        p.text(title, 45.0, 128.6, 13.5, R, "#345D94")
        if report_date:
            p.text(f"Report Dt: {report_date}", 797.0, 120.6, FS, B, "#000000", "r")
    else:
        p.text("FUND HORIZON", 45.8, 18.6, 12, B, NAVY)
        p.text("AMFI Registered Mutual Fund Distributor", 45.8, 33.0, 8, R)


def _matrix(p: _Pen, o: dict, top: float) -> float:
    names = [f["name"] for f in o["funds"]]
    lc = 184.7
    hw = [stringWidth(n, B, FS) + 18 for n in names]
    k = (796.2 - lc) / sum(hw)
    edge = [lc]
    for w in hw:
        edge.append(edge[-1] + w * k)
    n, y0 = len(names), top + 22.9
    bottom = y0 + ROW * n
    p.line(X0, top, X1, top, EDGE)
    p.line(45.4, top, 45.4, y0, EDGE)
    p.line(796.6, top, 796.6, bottom, EDGE)
    p.line(X0, y0, X1, y0, RULE, 1.5)
    p.text("Funds Overlap", 48.8, top + 16.0, FS, B, BLUE)
    for i, nm in enumerate(names):
        p.text(nm, edge[i] + 3, top + 16.0, FS, B, BLUE)
    for i, row in enumerate(o["matrix"]):
        t = y0 + ROW * i + 0.8
        for j, v in enumerate(row):
            if v is not None:
                p.rect(edge[j], t, edge[j + 1], t + ROW - 0.4, band(v, o["bands"]))
            cx = (edge[j] + edge[j + 1]) / 2
            p.text("-" if v is None else f"{num(v)}%", cx, t + 15.5, FS, B if v is None else R, "#000000", "c")
        p.text(names[i], 48.8, t + 15.5)
        yb = y0 + ROW * (i + 1) + 0.0
        p.line(45.4, yb, lc, yb)
        if i < n - 1:
            p.line(lc, yb, 795.9, yb, dotted=True)
    p.line(45.4, y0, 45.4, bottom)
    p.line(lc, y0, lc, bottom)
    p.line(lc, bottom, 797.0, bottom, EDGE)
    return bottom


def _legend(p: _Pen, o: dict, top: float) -> float:
    xs = [45.4, 100.0, 135.1, 185.7, 236.3, 286.8, 337.4, 388.0, 423.1]
    mid, bottom = top + 28.5, top + 57.0
    for y in (top, mid, bottom):
        p.line(45.0, y, 423.5, y)
    for x in xs:
        p.line(x, top, x, bottom)
    p.text("Range (%)", (xs[0] + xs[1]) / 2, top + 19.0, 7.5, B, "#000000", "c")
    p.text("Color", (xs[0] + xs[1]) / 2, mid + 18.9, 7.5, B, "#000000", "c")
    for i, b in enumerate(o["bands"]):
        p.rect(xs[i + 1] + 0.4, mid + 0.4, xs[i + 2] - 0.4, bottom - 0.3, b["color"])
        p.text(b["label"], (xs[i + 1] + xs[i + 2]) / 2, top + 19.0, 7.5, R, "#000000", "c")
    return bottom


def _split_head(fund: str) -> list[str]:
    return textwrap.wrap(f"{fund} Holdings (%)", 25)  # character wrap, so the breaks match the reference whatever the font


def build_overlap_pdf(t: dict[str, Any], report_date: str | None = None) -> bytes:
    o = t["overlap"]
    cols = [f["code"] for f in o["funds"]]
    names = [f["name"] for f in o["funds"]]
    date = report_date or datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%d-%m-%Y")
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(W, H), pageCompression=1)
    c.setTitle(t.get("title", "Multiple Schemes Overlap"))
    c.setAuthor("Fund Horizon")
    p = _Pen(c)
    _letterhead(p, True, t.get("title", "Multiple Schemes Overlap"), date)
    y = _matrix(p, o, 137.4)
    y = _legend(p, o, 285.9)

    heads = [_split_head(n) for n in names]
    hl = max(len(h) for h in heads)
    base = [stringWidth(h[0], B, FS) + 17 for h in heads]
    name_w = 199.8
    k = (X1 - X0 - name_w) / sum(base)
    ex = [X0 + name_w]
    for w in base:
        ex.append(ex[-1] + w * k)
    hh = 15.7 * hl + 7.2

    def header(top: float) -> float:
        p.line(X0, top, X1, top, EDGE)
        p.line(45.4, top, 45.4, top + hh, EDGE)
        p.line(796.6, top, 796.6, top + hh, EDGE)
        p.line(X0, top + hh, X1, top + hh, RULE, 1.5)
        p.text("Company Name", 48.8, top + 15.9 + 15.7 * (hl - 1), FS, B, BLUE)
        for i, h in enumerate(heads):
            for j, s in enumerate(h):
                p.text(s, ex[i] + 3, top + 15.9 + 15.7 * (hl - len(h) + j), FS, B, BLUE)
        return top + hh + 0.4

    ytop = 361.7
    y = header(ytop)
    rows = t["rows"]
    for i, r in enumerate(rows):
        lines = simpleSplit(str(r["scheme"]), R, FS, NAME_W) or [""]
        rh = ROW + LINE * (len(lines) - 1)
        if y + rh > BOTTOM:
            p.line(X0, y, X1, y, RULE)
            p.line(45.4, ytop, 45.4, y, EDGE)
            p.line(796.6, ytop, 796.6, y, EDGE)
            c.showPage()
            p = _Pen(c)
            _letterhead(p, False, "", date)
            ytop = 59.5
            y = header(ytop)
        for j, s in enumerate(lines):
            p.text(s, 48.8, y + 15.9 + LINE * j)
        for j, code in enumerate(cols):
            p.text(num(r.get(code)), ex[j] + 3, y + 15.9)
        y += rh
        last = i == len(rows) - 1
        if not last:
            p.line(45.4, y, 795.9, y, dotted=True)
    p.line(X0, y, X1, y, RULE)
    p.line(45.4, ytop, 45.4, y, EDGE)
    p.line(796.6, ytop, 796.6, y, EDGE)

    c.showPage()
    p = _Pen(c)
    _letterhead(p, False, "", date)
    st = ParagraphStyle("d", fontName=R, fontSize=9.5, leading=13, textColor=HexColor(GREY), alignment=TA_JUSTIFY, spaceAfter=4)
    Frame(45.5, 0, 763, H - 48, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0).addFromList([Paragraph(s, st) for s in DISCLAIMER], c)
    c.save()
    return buf.getvalue()

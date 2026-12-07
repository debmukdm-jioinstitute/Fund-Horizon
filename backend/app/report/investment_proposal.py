from __future__ import annotations
"""Investment presentation for every proposal option (A4 landscape): letterhead, summary with riskometer, scheme table,
historical returns, month-by-month cash flow, SIP top-up comparison, charts and disclaimer. Google Sans only."""

import io

from reportlab.graphics.shapes import Drawing, Polygon, Rect, String, Wedge
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import CondPageBreak, Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.backoffice.fh_history import today_ist
from app.backoffice.investment_proposal import RISKS
from app.report import charts
from app.report.fmt import inr, xml_escape
from app.report.fonts import BODY_FONT as R, BOLD_FONT as B
from app.report.overlap_pdf import BLUE, DISCLAIMER, EDGE, GREY, H, RULE, W, X0, X1, _letterhead, _Pen

BRAND = ["#183883", "#5BB031", "#13A89E", "#F2A541", "#6C8EAD", "#8E5572", "#B8B8D1", "#3D5A80", "#98C1D9"]
WIDTH = X1 - X0
BAR = "#F2F2F2"
CELL = ParagraphStyle("c", fontName=R, fontSize=8, leading=10)
HEAD = ParagraphStyle("h", parent=CELL, fontName=B, textColor=HexColor(BLUE))
NOTE = ParagraphStyle("n", parent=CELL, fontSize=7, leading=11)
PERIODS = ["1 Yr", "3 Yrs", "5 Yrs", "10 Yrs"]


def _img(png: bytes, w_mm: float) -> Image:
    from PIL import Image as PILImage
    w, h = PILImage.open(io.BytesIO(png)).size
    return Image(io.BytesIO(png), width=w_mm * mm, height=w_mm * mm * h / w, hAlign="LEFT")


def _kpi(x: dict) -> str:
    v = x["value"]
    return inr(v) if x["fmt"] == "inr" else f"{v:g}%" if x["fmt"] == "pct" else f"{v:g} Years" if x["fmt"] == "yrs" else str(v)


def _summary(client: str, risk: str, kpis: list[dict]) -> Table:
    """Investor, the option's key figures and the riskometer, in as many columns as fit; more than six figures wrap to a second band."""
    centre = ParagraphStyle("m", parent=CELL, fontName=B, alignment=1)
    items = [("Investor Name", _p(client or "-", centre), False)] + [(x["label"], _kpi(x), bool(x.get("main"))) for x in kpis]
    per = len(items) if len(items) <= 7 else (len(items) + 1) // 2
    gauge_w = 160
    col = (WIDTH - gauge_w) / per
    rows, style = [], [("ALIGN", (0, 1), (-1, -1), "CENTER")]
    for k in range(0, len(items), per):
        band = items[k:k + per] + [("", "", False)] * (per - len(items[k:k + per]))
        top = len(rows) + 1
        rows += [[a for a, _, _ in band] + ["Risk Profile" if k == 0 else ""], [b for _, b, _ in band] + [_gauge(risk, gauge_w - 14) if k == 0 else ""]]
        style += [("FONT", (0, top), (per - 1, top), B, 8), ("TEXTCOLOR", (0, top), (per - 1, top), HexColor(BLUE)), ("FONT", (0, top + 1), (per - 1, top + 1), B, 8)]
        style += [x for i, (_, _, main) in enumerate(band) if main
                  for x in (("TEXTCOLOR", (i, top + 1), (i, top + 1), HexColor("#4C9A2A")), ("FONTSIZE", (i, top + 1), (i, top + 1), 9.5))]
    if len(rows) > 2:
        style += [("SPAN", (per, 2), (per, len(rows)))]
    return _box("Investment Presentation - Summary", rows, [col] * per + [gauge_w], extra=tuple(style))


def _p(v, style=CELL) -> Paragraph:
    return Paragraph(xml_escape(v), style)


def _box(title: str, rows: list[list], widths: list[float], heads: int = 1, extra: tuple = ()) -> Table:
    """A titled, bordered table; the title and column headings repeat when it runs onto the next page."""
    data = [[Paragraph(title, ParagraphStyle("t", parent=HEAD, fontSize=9, leading=12))] + [""] * (len(widths) - 1)] + rows
    t = Table(data, colWidths=widths, repeatRows=heads + 1)
    t.setStyle(TableStyle([
        ("SPAN", (0, 0), (-1, 0)), ("BACKGROUND", (0, 0), (-1, 0), HexColor(BAR)), ("BOX", (0, 0), (-1, -1), 0.8, HexColor(EDGE)),
        ("FONT", (0, 1), (-1, -1), R, 8), ("FONT", (0, 1), (-1, heads), B, 8), ("TEXTCOLOR", (0, 1), (-1, heads), HexColor(BLUE)),
        ("LINEBELOW", (0, heads), (-1, heads), 0.8, HexColor("#000000")), ("LINEBELOW", (0, heads + 1), (-1, -2), 0.6, HexColor("#999999"), 1, (1, 2)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5), *extra,
    ]))
    return t


def _gauge(risk: str, width: float) -> Drawing | str:
    if risk not in RISKS:
        return "Not selected"
    d = Drawing(width, 36)
    seg = width / 5
    for i, c in enumerate(["#9CC653", "#C5CF5B", "#E0B252", "#D69256", "#B85A55"]):
        d.add(Rect(i * seg, 13, seg, 9, fillColor=HexColor(c), strokeColor=None))
    i = RISKS.index(risk)
    x = (i + 0.5) * seg
    d.add(Polygon([x - 5, 25, x + 5, 25, x, 14], fillColor=HexColor("#16215C"), strokeColor=None))
    d.add(String(0, 28, "Riskometer", fontName=B, fontSize=6.5))
    d.add(String(x, 3, risk, fontName=B, fontSize=6.5, textAnchor="start" if i == 0 else "end" if i == 4 else "middle", fillColor=HexColor("#444444")))
    return d


INK, MUTED, LINE, DEEP = "#0F172A", "#64748B", "#CBDCF7", "#1E40AF"
SHADES = ["#1E40AF", "#38BDF8", "#0D9488", "#93C5FD", "#172554", "#0284C7", "#5EEAD4", "#64748B", "#7DD3FC"]
SMALL = ParagraphStyle("s", parent=CELL, fontSize=7, leading=9, textColor=HexColor(INK))
HALF = (WIDTH - 8) / 2


def _card(title: str, body, width: float, aside: str = "") -> Table:
    head = Table([[Paragraph(title, ParagraphStyle("ct", parent=SMALL, fontName=B, fontSize=8.5, leading=11)),
                   Paragraph(aside, ParagraphStyle("ca", parent=SMALL, alignment=2, textColor=HexColor(MUTED)))]],
                 colWidths=[(width - 16) * 0.7, (width - 16) * 0.3], style=[("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)])
    return Table([[head], [body]], colWidths=[width], style=[
        ("BOX", (0, 0), (-1, -1), 0.6, HexColor(LINE)), ("LINEBELOW", (0, -1), (-1, -1), 1.6, HexColor("#93C5FD")), ("LINEBELOW", (0, 0), (-1, 0), 0.5, HexColor("#DBEAFE")),
        ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("VALIGN", (0, 0), (-1, -1), "TOP")])


def _two(a, b, wa: float = HALF) -> Table:
    return Table([[a, "", b]], colWidths=[wa, 8, WIDTH - 8 - wa], style=[("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                 ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)])


def _alloc(rows: list[tuple[str, float]], width: float, centre: str) -> Drawing:
    """Donut beside a legend with a thin share bar under each name."""
    height = max(70, 15 * len(rows))
    d = Drawing(width, height)
    cx, cy, start = 44, height / 2, 90.0
    for i, (_, share) in enumerate(rows):
        sweep = 360 * share / 100
        if sweep > 0.2:
            d.add(Wedge(cx, cy, 33, start - sweep, start, radius1=22, fillColor=HexColor(SHADES[i % len(SHADES)]), strokeColor=white, strokeWidth=0.5))
        start -= sweep
    d.add(String(cx, cy - 3, centre, fontName=B, fontSize=8.5, textAnchor="middle", fillColor=HexColor(INK)))
    left, y = 100, cy + 15 * len(rows) / 2
    for i, (name, share) in enumerate(rows):
        shade = HexColor(SHADES[i % len(SHADES)])
        y -= 15
        d.add(Rect(left, y + 7, 6, 6, fillColor=shade, strokeColor=None))
        d.add(String(left + 10, y + 7, name if len(name) <= 52 else name[:51] + "…", fontName=R, fontSize=7, fillColor=HexColor(INK)))
        d.add(String(width, y + 7, f"{share:.1f}%", fontName=B, fontSize=7, textAnchor="end", fillColor=HexColor(INK)))
        d.add(Rect(left, y + 2, width - left, 2, fillColor=HexColor("#E2E8F0"), strokeColor=None))
        d.add(Rect(left, y + 2, (width - left) * share / 100, 2, fillColor=shade, strokeColor=None))
    return d


def _data_table(head: list[str], rows: list[list], widths: list[float], left: int = 1) -> Table:
    h = ParagraphStyle("th", parent=SMALL, fontName=B, textColor=HexColor(MUTED))
    num = ParagraphStyle("thn", parent=h, alignment=2)
    data = [[Paragraph(x, h if i < left else num) for i, x in enumerate(head)]] + [[_p(x, SMALL) if i < left else x for i, x in enumerate(r)] for r in rows]
    return Table(data, colWidths=widths, repeatRows=1, style=[
        ("FONT", (left, 1), (-1, -1), R, 7), ("ALIGN", (left, 0), (-1, -1), "RIGHT"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BACKGROUND", (0, 0), (-1, 0), HexColor("#EFF6FF")), ("LINEBELOW", (0, 0), (-1, -2), 0.4, HexColor("#DBEAFE")),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)])


def _glance(r: dict, client: str) -> list:
    """The dashboard page: headline figures, two charts, two allocations, schedule, risk figures and scheme analytics."""
    rep, g = r["report"], r["report"]["glance"]
    title = Paragraph(f'<font color="#2563EB" size="7">INVESTMENT REPORT · {r["years"]:g} YEARS</font><br/>Your Plan at a Glance',
                      ParagraphStyle("gt", fontName=B, fontSize=14, leading=16, textColor=HexColor(INK)))
    cells = [Paragraph(f'<font color="{MUTED}" size="6.5">{xml_escape(k["label"].upper())}</font><br/>'
                       f'<font color="{DEEP if k["main"] else INK}">{k["value"]}</font>' + (f' <font color="#1D4ED8" size="7">{k["badge"]}</font>' if k["badge"] else ""),
                       ParagraphStyle("k", fontName=B, fontSize=11, leading=13)) for k in g["kpis"]]
    style = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, -1), 0, white)]
    for i, k in enumerate(g["kpis"]):
        style += [("BOX", (1 + i * 2, 0), (1 + i * 2, 0), 0.6, HexColor("#BFDBFE")), ("LINEBELOW", (1 + i * 2, 0), (1 + i * 2, 0), 1.6, HexColor("#2563EB" if k["main"] else "#93C5FD")),
                  ("BACKGROUND", (1 + i * 2, 0), (1 + i * 2, 0), HexColor("#E0EEFF" if k["main"] else "#F6F9FF"))]
    spaced = [c for cell in cells for c in (cell, "")][:-1]
    widths = [w for _ in cells for w in (132, 6)][:-1]
    header = Table([[title] + spaced], colWidths=[WIDTH - sum(widths)] + widths, style=style)

    value_label, invested_label = rep["curve_labels"]
    img_w = (HALF - 18) / mm
    charts_row = _two(_card("Projected Growth", _img(charts.growth_chart(r["curve"], value_label, invested_label), img_w), HALF),
                      _card(g["bars"]["title"], _img(charts.depth_bars(g["bars"]), img_w), HALF))
    by_scheme = sorted(((x["name"].split(" - ")[0], x["alloc_pct"]) for x in r["schemes"]), key=lambda t: -t[1])
    by_cat = sorted(((c["name"], c["pct"]) for c in r["category"]), key=lambda t: -t[1])
    alloc_row = _two(_card("Fund Allocation", _alloc(by_scheme, HALF - 16, "100%"), HALF, f"{len(by_scheme)} schemes"),
                     _card("Category Split", _alloc(by_cat, HALF - 16, str(len(by_cat))), HALF, f"{len(by_cat)} categories"))

    wide = WIDTH * 0.52
    cols = g["schedule"]["head"]
    schedule = _card("Year-by-Year Projection (Rs.)", _data_table(cols, g["schedule"]["rows"], [(wide - 16) / len(cols)] * len(cols)), wide)
    side = WIDTH - 8 - wide
    boxes = [Paragraph(f'<font color="{MUTED}" size="6.5">{xml_escape(k.upper())}</font><br/>{xml_escape(v)}', ParagraphStyle("rv", fontName=B, fontSize=10, leading=12, textColor=HexColor(INK))) for k, v in g["risk"]]
    grid = Table([boxes[i:i + 3] for i in range(0, len(boxes), 3)], colWidths=[(side - 16) / 3] * 3, style=[
        ("INNERGRID", (0, 0), (-1, -1), 3, white), ("BACKGROUND", (0, 0), (-1, -1), HexColor("#F1F6FF")), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)])
    risk = _card("Portfolio Risk and Return", grid, side, "3 Years")

    head = g["table"]["head"]
    rest = len(head) - 2
    scheme_table = _card("Scheme-Level Analytics", _data_table(head, g["table"]["rows"], [(WIDTH - 16) * 0.28, (WIDTH - 16) * 0.16] + [(WIDTH - 16) * 0.56 / rest] * rest, left=2), WIDTH)

    foot = Paragraph(xml_escape(f"Prepared for {client or '-'} · {today_ist():%d-%m-%Y} · Projections are illustrative and subject to market risks. {g['risk_note']}"),
                     ParagraphStyle("gf", parent=SMALL, fontSize=6.5, textColor=HexColor(MUTED)))
    gap = Spacer(1, 5)
    return [header, gap, charts_row, gap, alloc_row, gap, _two(schedule, risk, wide), gap, KeepTogether([scheme_table, Spacer(1, 4), foot])]


def _board(h: dict) -> list:
    """Schemes ranked by yearly growth. Paper has no tabs, so it shows 5 Years (or the longest shorter period); the table above has every period."""
    pick = next((b for k in (2, 1, 0, 3) if (b := h["board"][k])["rows"]), None)
    if not pick:
        return []
    best = pick["rows"][0]
    big = ParagraphStyle("bt", fontName=B, fontSize=14, leading=17, textColor=HexColor(INK))
    sub = ParagraphStyle("bs", parent=SMALL, fontSize=8, leading=11, textColor=HexColor(MUTED))
    name = ParagraphStyle("bn", parent=SMALL, fontName=B, fontSize=9, leading=11)
    right = ParagraphStyle("br", parent=name, fontSize=11, leading=13, alignment=2)
    head = [Paragraph(h["board_title"], big), Paragraph(f"{pick['note']} Period: {pick['period']}.", sub), Spacer(1, 6)]
    top = Table([[[Paragraph(f"Best in {pick['period']}: {xml_escape(best['name'])}", name), Paragraph(f"{best['line']} about {best['rupees'].lstrip('+-')}", sub)],
                  [Paragraph(best["rate"], ParagraphStyle("bv", parent=right, textColor=HexColor(DEEP))), Paragraph("Highest yearly growth", ParagraphStyle("bh", parent=sub, alignment=2))]]],
                colWidths=[WIDTH - 180, 180], style=[("BACKGROUND", (0, 0), (-1, -1), HexColor("#E0EEFF")), ("BOX", (0, 0), (-1, -1), 0.6, HexColor("#93C5FD")),
                ("LINEBEFORE", (0, 0), (0, 0), 3, HexColor(DEEP)), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 12), ("RIGHTPADDING", (0, 0), (-1, -1), 12)])
    rows = []
    for x in pick["rows"]:
        bar = Drawing(250, 10)
        bar.add(Rect(0, 1, 250, 8, fillColor=HexColor("#E2ECFA"), strokeColor=HexColor("#BFDBFE"), strokeWidth=0.4))
        fill = 2.5 * x["width"]
        bar.add(Rect(0, 1, fill, 8, fillColor=HexColor("#2563EB" if x["rank"] > 1 else DEEP), strokeColor=None))
        bar.add(Rect(max(fill - 1.2, 0), 1, 1.2, 8, fillColor=HexColor(INK), strokeColor=None))
        first = x["rank"] == 1
        badge = ParagraphStyle("bb", parent=sub, fontName=B, fontSize=7, leading=9, alignment=2, textColor=HexColor(DEEP))
        rows.append([Paragraph(f"#{x['rank']}", ParagraphStyle("rk", parent=name, alignment=1, textColor=white if first else HexColor(DEEP))),
                     [Paragraph(xml_escape(x["name"]), name), Paragraph(xml_escape(x["about"]), sub)],
                     [bar, Paragraph(f'{x["line"]} <font color="#1D4ED8"><b>{x["rupees"]}</b></font>', sub)],
                     [Paragraph(x["rate"], right), Paragraph(x["badge"], badge)]])
    table = Table(rows, colWidths=[34, WIDTH - 34 - 266 - 130, 266, 130], style=[
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, -1), 1.4, HexColor("#BFDBFE")), ("LINEABOVE", (0, 0), (-1, 0), 0.5, HexColor("#DBEAFE")),
        ("BACKGROUND", (0, 0), (0, 0), HexColor(DEEP)), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)])
    young = f" Not old enough for {pick['period']}: {', '.join(pick['young'])}." if pick["young"] else ""
    tip = Paragraph(xml_escape(f"Tip: Look at 5 Years or 10 Years to see steady long-term growth. Past growth does not guarantee future returns.{young}"), sub)
    return [CondPageBreak(260), *head, top, Spacer(1, 6), table, Spacer(1, 5), tip]


def build_pdf(r: dict, client: str, risk: str, purpose: str) -> bytes:
    rep = r["report"]
    name = r["title"].replace(" Custom", "")
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=(W, H), leftMargin=X0, rightMargin=W - X1, topMargin=48, bottomMargin=26,
                            title=f"Investment Presentation - {name}", author="Fund Horizon")

    def head(first: bool):
        def draw(c, d):
            c.saveState()
            _letterhead(_Pen(c), first, "", "")
            c.setFont(R, 7)
            c.setFillColor(HexColor(GREY))
            c.drawRightString(X1, 14, f"Page {d.page}")
            c.restoreState()
        return draw

    gap = Spacer(1, 8)
    s: list = [Spacer(1, 58), Paragraph(xml_escape(f"Investment Presentation - {name} (Investment Purpose: {purpose})"),
                                        ParagraphStyle("title", fontName=R, fontSize=14, leading=18, textColor=HexColor("#345D94"), spaceAfter=6)),
               _summary(client, risk, r["kpis"])]

    t = rep["schemes"]
    money = len(t["total"])
    heads = [h.replace(" Amount", "\nAmount").replace("Total Invested", "Total\nInvested").replace("Expected Return", "Expected\nReturn") for h in t["head"]]
    rows = [heads] + [[_p(x[0]), x[1], _p(x[2]), _p(x[3])] + x[4:] for x in t["rows"]] + [["Grand Total :"] + [""] * 5 + t["total"]]
    n = len(rows)
    widths = [62, 100, 56, 48, 52] + [74] * money
    s += [gap, _box("Suggested Schemes", rows, [WIDTH - sum(widths)] + widths, extra=(
        ("ALIGN", (5, 1), (-1, -1), "RIGHT"), ("SPAN", (0, n), (5, n)), ("ALIGN", (0, n), (5, n), "RIGHT"), ("FONT", (0, n), (-1, n), B, 8),
        ("LINEABOVE", (0, n), (-1, n), 0.8, HexColor(EDGE)))),
        Spacer(1, 6), Paragraph("Note: Expected returns are the category assumptions (mean 10-year rolling returns, AMFI circular 135/BP/109/2023-24) unless changed "
                                "by the adviser. They are not guaranteed.", NOTE)]

    for h in rep["history"]:
        rows = [[""] + [c for label in PERIODS for c in (label, "", "")], ["Scheme Name"] + h["head"] * 4] + [[_p(x[0])] + x[1:] for x in h["rows"]]
        style: list = [("ALIGN", (1, 1), (-1, -1), "RIGHT"), ("ALIGN", (1, 1), (-1, 1), "CENTER")]
        for i, tint in enumerate(["#E8F4E1", "#FDF3D9", "#E8EEFA", "#FBEDED"]):
            a = 1 + 3 * i
            style += [("SPAN", (a, 1), (a + 2, 1)), ("BACKGROUND", (a, 1), (a + 2, -1), HexColor(tint))]
        s += [gap, CondPageBreak(90), _box(h["title"], rows, [WIDTH - 12 * 51] + [51] * 12, heads=2, extra=tuple(style))]

    flow = rep["cashflow"]
    half = (len(flow["rows"]) + 1) // 2
    rows = [flow["head"] + [""] + flow["head"]] + [flow["rows"][i] + [""] + (flow["rows"][half + i] if half + i < len(flow["rows"]) else [""] * 5) for i in range(half)]
    side = [44, 96, 90, 68, 78]
    style = [("ALIGN", (0, 1), (-1, -1), "RIGHT")]
    for a in (0, 6):
        style += [("ALIGN", (a, 1), (a, -1), "CENTER"), ("BOX", (a, 1), (a + 4, -1), 0.6, HexColor(EDGE)),
                  ("ROWBACKGROUNDS", (a, 2), (a + 4, -1), [HexColor("#F8F8F8"), white])]
    flow_box = _box(flow["title"], rows, side + [WIDTH - 2 * sum(side)] + side, extra=tuple(style))
    flow_box.setStyle(TableStyle([("LINEBELOW", (0, 2), (-1, -2), 0, white)]))  # drop the dotted rule across the gutter
    flow_box.setStyle(TableStyle([("LINEBELOW", (a, 1), (a + 4, -1), 0.4, HexColor(EDGE)) for a in (0, 6)]))
    s += [gap, CondPageBreak(120), flow_box]

    top = rep["topup"]
    if top:
        rows = [top["head"]] + top["rows"]
        s += [gap, KeepTogether(_box(f"{top['title']}<br/>{top['subtitle']}", rows, [WIDTH - 590, 90, 105, 90, 95, 120, 90],
                                     extra=(("ALIGN", (1, 1), (-1, -1), "RIGHT"), ("FONT", (5, 3), (-1, -1), B, 8.5))))]

    s += [PageBreak(), *_glance(r, client)]
    for h in rep["history"]:
        s += [Spacer(1, 8), *_board(h)]

    st = ParagraphStyle("d", fontName=R, fontSize=9, leading=12.5, textColor=HexColor(GREY), alignment=TA_JUSTIFY, spaceAfter=4)
    s += [Spacer(1, 14), KeepTogether([Paragraph(x, st) for x in DISCLAIMER])]
    doc.build(s, onFirstPage=head(True), onLaterPages=head(False))
    return buf.getvalue()

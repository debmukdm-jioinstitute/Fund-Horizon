from __future__ import annotations
"""SIP investment presentation (A4 landscape): letterhead, summary with riskometer, scheme table, Rs.10,000 historical SIP,
month-by-month cash flow, annual top-up comparison, charts and disclaimer. Google Sans only."""

import io

from reportlab.graphics.shapes import Drawing, Polygon, Rect, String
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import CondPageBreak, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.backoffice.investment_proposal import RISKS
from app.report import charts
from app.report.fmt import inr, xml_escape
from app.report.fonts import BODY_FONT as R, BOLD_FONT as B
from app.report.investment_proposal import BRAND, _img
from app.report.overlap_pdf import BLUE, DISCLAIMER, EDGE, GREY, H, RULE, W, X0, X1, _letterhead, _Pen

WIDTH = X1 - X0
BAR = "#F2F2F2"
CELL = ParagraphStyle("c", fontName=R, fontSize=8, leading=10)
HEAD = ParagraphStyle("h", parent=CELL, fontName=B, textColor=HexColor(BLUE))
NOTE = ParagraphStyle("n", parent=CELL, fontSize=7, leading=11)


def _n(v) -> str:
    return "-" if v is None else inr(v).replace("₹", "")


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
    label = {1: "Moderately Conservative", 3: "Moderately Aggressive"}.get(i, risk)
    d.add(String(x, 3, label, fontName=B, fontSize=6.5, textAnchor="start" if i == 0 else "end" if i == 4 else "middle", fillColor=HexColor("#444444")))
    return d


def build_sip_pdf(r: dict, client: str, risk: str, purpose: str) -> bytes:
    rep, years = r["sip_report"], f"{r['years']:g} Years"
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=(W, H), leftMargin=X0, rightMargin=W - X1, topMargin=48, bottomMargin=26,
                            title="Investment Presentation - SIP", author="Fund Horizon")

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
    s: list = [Spacer(1, 58), Paragraph(xml_escape(f"Investment Presentation - SIP (Investment Purpose: {purpose})"),
                                        ParagraphStyle("title", fontName=R, fontSize=14, leading=18, textColor=HexColor("#345D94"), spaceAfter=6))]

    invested, fv, centre = r["invested"], r["future_value"], ParagraphStyle("m", parent=CELL, fontName=B, alignment=1)
    ret = f"{r['expected_return']:g}%"
    widths = [92, 66, 62, 80, 78, 78, 94]
    widths.append(WIDTH - sum(widths))
    s.append(_box("Investment Presentation - Summary", [
        ["Investor Name", "SIP Amount", "SIP Period", "Expected Return", "Total Invested", "Total Growth", "Total Future Value", "Risk Profile"],
        [_p(client or "-", centre), inr(r["sip"]), years, ret, inr(invested), inr(fv - invested), inr(fv), _gauge(risk, widths[-1] - 14)],
    ], widths, extra=(("ALIGN", (0, 1), (-1, -1), "CENTER"), ("FONT", (0, 2), (-1, 2), B, 8), ("TEXTCOLOR", (6, 2), (6, 2), HexColor("#4C9A2A")),
                      ("FONTSIZE", (6, 2), (6, 2), 9.5))))

    rows = [["Scheme", "Inception Date", "Category", "Risk-O-Meter", "Period", "SIP Expected\nReturn (%)", "Monthly SIP\nAmt (Rs.)", "Total\nInvested (Rs.)", "Future Value"]]
    rows += [[_p(x["name"]), x["inception"], _p(x["category"]), _p(x["riskometer"]), years, f"{x['exp_ret']:g}%", inr(x["sip"]), inr(x["invested"]), inr(x["fv"])] for x in rep["schemes"]]
    rows.append(["Grand Total :", "", "", "", "", "", inr(r["sip"]), inr(invested), inr(fv)])
    n = len(rows)
    s += [gap, _box("Suggested SIP Schemes", rows, [WIDTH - 540, 62, 100, 62, 48, 62, 64, 72, 70], extra=(
        ("ALIGN", (5, 1), (-1, -1), "RIGHT"), ("SPAN", (0, n), (5, n)), ("ALIGN", (0, n), (5, n), "RIGHT"), ("FONT", (0, n), (-1, n), B, 8),
        ("LINEABOVE", (0, n), (-1, n), 0.8, HexColor(EDGE)))),
        Spacer(1, 6), Paragraph("Note: Expected returns are the category assumptions (mean 10-year rolling returns, AMFI circular 135/BP/109/2023-24) unless changed "
                                "by the adviser. They are not guaranteed.", NOTE)]

    periods = [("1", "1 Yr"), ("3", "3 Yrs"), ("5", "5 Yrs"), ("10", "10 Yrs")]
    rows = [[""] + [c for _, label in periods for c in (label, "", "")], ["Scheme Name"] + ["Tot SIP Inv", "Curr Value", "XIRR (%)"] * 4]
    for h in rep["history"]:
        row = [_p(h["name"])]
        for k, _ in periods:
            v = h[k]
            row += ["-"] * 3 if v is None else [_n(v["invested"]), _n(v["value"]), "-" if v["xirr"] is None else f"{v['xirr']:.2f}"]
        rows.append(row)
    style: list = [("ALIGN", (1, 1), (-1, -1), "RIGHT"), ("ALIGN", (1, 1), (-1, 1), "CENTER")]
    for i, tint in enumerate(["#E8F4E1", "#FDF3D9", "#E8EEFA", "#FBEDED"]):
        a = 1 + 3 * i
        style += [("SPAN", (a, 1), (a + 2, 1)), ("BACKGROUND", (a, 1), (a + 2, -1), HexColor(tint))]
    s += [gap, CondPageBreak(90), _box("Growth of Rs. 10,000 Monthly SIP - (Historical Return)", rows, [WIDTH - 12 * 51] + [51] * 12, heads=2, extra=tuple(style))]

    flow = rep["cashflow"]
    half = (len(flow) + 1) // 2
    cols = ["Month", "Balance at Start", "SIP Amount", "Gain", "Balance at End"]
    cells = lambda x: [str(x["month"]), _n(x["start"]), _n(x["sip"]), _n(x["gain"]), _n(x["end"])]  # noqa: E731
    rows = [cols + [""] + cols] + [cells(flow[i]) + [""] + (cells(flow[half + i]) if half + i < len(flow) else [""] * 5) for i in range(half)]
    side = [44, 96, 78, 68, 90]
    style = [("ALIGN", (0, 1), (-1, -1), "RIGHT")]
    for a in (0, 6):
        style += [("ALIGN", (a, 1), (a, -1), "CENTER"), ("BOX", (a, 1), (a + 4, -1), 0.6, HexColor(EDGE)),
                  ("LINEBELOW", (a, 1), (a + 4, -1), 0.4, HexColor(EDGE)), ("ROWBACKGROUNDS", (a, 2), (a + 4, -1), [HexColor("#F8F8F8"), white])]
    flow_box = _box("SIP Cash Flow", rows, side + [WIDTH - 2 * sum(side)] + side, extra=tuple(style))
    flow_box.setStyle(TableStyle([("LINEBELOW", (0, 2), (-1, -2), 0, white)]))  # drop the dotted rule across the gutter
    flow_box.setStyle(TableStyle([("LINEBELOW", (a, 1), (a + 4, -1), 0.4, HexColor(EDGE)) for a in (0, 6)]))
    s += [gap, CondPageBreak(120), flow_box]

    rows = [["Top-up", "Initial SIP Amount", "Total Amount Invested", "Total Growth", "Total Future Value", "Enhanced Growth Amount", "Enhanced Growth (%)"]]
    for t in rep["topup"]:
        rows.append([f"SIP Amount With {t['pct']}% Annual Top-up" if t["pct"] else "SIP Amount Without Top-up", _n(t["initial"]), _n(t["invested"]),
                     _n(t["growth"]), _n(t["fv"]), _n(t["extra"]), "-" if t["extra_pct"] is None else f"{t['extra_pct']:.2f}"])
    s += [gap, KeepTogether(_box(f"SIP with Top-up - {years}<br/>(What if you do the SIP with Annual Top up)", rows, [WIDTH - 590, 90, 105, 90, 95, 120, 90],
                                 extra=(("ALIGN", (1, 1), (-1, -1), "RIGHT"), ("FONT", (5, 3), (-1, -1), B, 8.5))))]

    curve = [{"year": x["month"] / 12, "invested": x["month"] * x["sip"], "value": x["end"]} for x in flow]
    mix = {c["name"]: c["pct"] for c in r["category"]}
    schemes = {h["name"][:40]: x["sip"] / r["sip"] * 100 for h, x in zip(rep["history"], rep["schemes"])}
    pair = lambda a, b: Table([[_img(a, 128), _img(b, 128)]], colWidths=[WIDTH / 2] * 2, style=[("VALIGN", (0, 0), (-1, -1), "TOP")])  # noqa: E731
    title = ParagraphStyle("v", parent=HEAD, fontSize=11, leading=15, spaceAfter=6)
    s += [CondPageBreak(250), KeepTogether([Spacer(1, 10), Paragraph("Your SIP at a Glance", title),
                                            pair(charts.growth_chart(curve, "Projected value", "Amount invested"), charts.topup_bar(rep["topup"]))]),
          KeepTogether([Spacer(1, 8), pair(charts.donut(schemes, BRAND), charts.donut(mix, BRAND))]),
          KeepTogether([Spacer(1, 8), _img(charts.xirr_bar(rep["history"]), 138)])]

    st = ParagraphStyle("d", fontName=R, fontSize=9, leading=12.5, textColor=HexColor(GREY), alignment=TA_JUSTIFY, spaceAfter=4)
    s += [Spacer(1, 14), KeepTogether([Paragraph(x, st) for x in DISCLAIMER])]
    doc.build(s, onFirstPage=head(True), onLaterPages=head(False))
    return buf.getvalue()

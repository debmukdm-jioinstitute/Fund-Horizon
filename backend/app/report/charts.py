from __future__ import annotations
from app.db.d1 import on_workers
from fastapi import HTTPException

"""matplotlib charts rendered offline to PNG bytes (Agg backend)."""

import io
import textwrap

if not on_workers():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter
    import app.report.fonts  # noqa: F401  (sets Google Sans as the matplotlib default)
from app.report.fmt import short_inr

NAVY, TEAL, GREY = "#0B2545", "#13A89E", "#8D99AE"
PALETTE = ["#0B2545", "#13A89E", "#F2A541", "#6C8EAD", "#8E5572", "#B8B8D1", "#3D5A80", "#98C1D9", "#E0FBFC"]
LABELS = {
    "large_cap": "Large cap", "flexi_cap": "Flexi cap", "mid_cap": "Mid cap", "small_cap": "Small cap",
    "corporate_bond": "Corporate bond", "banking_psu": "Banking & PSU", "short_duration": "Short duration",
    "gold": "Gold", "liquid": "Liquid",
}


def _png(fig) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return buf.getvalue()


def donut(by_category: dict[str, float], palette: list[str] | None = None) -> bytes:
    items = [(LABELS.get(k, k), v) for k, v in sorted(by_category.items(), key=lambda kv: -kv[1]) if v > 0]
    fig, ax = plt.subplots(figsize=(4.2, 3.4))
    wedges, _ = ax.pie([v for _, v in items], colors=(palette or PALETTE)[: len(items)], startangle=90,
                       wedgeprops=dict(width=0.38, edgecolor="white"))
    ax.legend(wedges, [f"{n} {v:.1f}%" for n, v in items], loc="center left", bbox_to_anchor=(1, 0.5),
              frameon=False, fontsize=8)
    ax.set(aspect="equal")
    return _png(fig)


def stress_chart(path: list[dict]) -> bytes:
    fig, ax = plt.subplots(figsize=(6.4, 2.8))
    ax.plot([p["date"] for p in path], [p["value"] for p in path], color=TEAL, lw=1.6)
    ax.axhline(path[0]["value"], color=GREY, lw=0.6, ls="--")
    step = max(len(path) // 6, 1)
    ax.set_xticks([p["date"] for p in path][::step], [p["date"][:4] for p in path][::step], fontsize=8)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: short_inr(v)))
    ax.tick_params(axis="y", labelsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("Illustrative ₹10 lakh invested in this mix (past data)", fontsize=9, color=NAVY)
    return _png(fig)


def backtest_chart(growth: list[dict]) -> bytes:
    fig, ax = plt.subplots(figsize=(6.4, 2.4))
    ax.plot([g["d"] for g in growth], [g["v"] for g in growth], color=TEAL, lw=1.6)
    ax.axhline(100, color=GREY, lw=0.6, ls="--")
    step = max(len(growth) // 6, 1)
    ax.set_xticks([g["d"] for g in growth][::step], [g["d"][:4] for g in growth][::step], fontsize=8)
    ax.tick_params(axis="y", labelsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("Growth of 100 invested in this split (past data)", fontsize=9, color=NAVY)
    return _png(fig)


def fan_chart(fan: list[dict], target: float, title: str) -> bytes:
    xs = [f["year"] for f in fan]
    fig, ax = plt.subplots(figsize=(3.9, 2.2))
    ax.fill_between(xs, [f["p10"] for f in fan], [f["p90"] for f in fan], color=TEAL, alpha=0.25, label="P10-P90")
    ax.plot(xs, [f["p50"] for f in fan], color=NAVY, lw=1.5, label="Median")
    ax.axhline(target, color="#C0392B", lw=1, ls="--", label="Goal (inflated)")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: short_inr(v)))
    ax.tick_params(labelsize=7)
    ax.set_xlabel("Years", fontsize=7)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(fontsize=6, frameon=False, loc="upper left")
    ax.set_title(title, fontsize=8, color=NAVY)
    return _png(fig)


def growth_chart(curve: list[dict], value_label: str = "Projected value", invested_label: str = "Amount invested") -> bytes:
    """Money put in vs projected value, point by point (curve = [{year, invested, value}])."""
    xs = [p["year"] for p in curve]
    vals = [p["value"] for p in curve]
    fig, ax = plt.subplots(figsize=(5.3, 1.48))
    ax.fill_between(xs, vals, [p["invested"] for p in curve], color="#38BDF8", alpha=0.25, lw=0)
    ax.plot(xs, vals, color="#1D4ED8", lw=1.8, marker="s", ms=2.6, label=value_label)
    ax.plot(xs, [p["invested"] for p in curve], color="#64748B", lw=1.1, ls="--", label=invested_label)
    ax.annotate(short_inr(vals[-1]), (xs[-1], vals[-1]), xytext=(0, 6), textcoords="offset points", ha="right", fontsize=7, color="white",
                bbox=dict(boxstyle="square,pad=0.3", fc="#1E40AF", ec="none"))
    ax.set_ylim(0, max(max(vals), max(p["invested"] for p in curve)) * 1.18)
    ax.set_xlabel("Years", fontsize=6.5, color="#64748B")
    _soft_axes(ax)
    ax.legend(fontsize=6.5, frameon=False, loc="upper left")
    return _png(fig)


def _soft_axes(ax) -> None:
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: short_inr(v)))
    ax.tick_params(labelsize=6.5, colors="#64748B", length=0)
    ax.grid(axis="y", color="#94A3B8", alpha=0.25, ls="--", lw=0.7)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color("#94A3B8")


def depth_bars(bars: dict) -> bytes:
    """Stacked two-part bars drawn with a side and top face (bars = the glance's {labels, rows:[{name, a, b, total, label}]})."""
    from matplotlib.patches import Polygon
    rows = bars["rows"]
    top = max(max(r["total"], r["a"]) for r in rows) or 1
    fig, ax = plt.subplots(figsize=(5.3, 1.48))
    w, dx, dy = 0.5, 0.09, top * 0.035
    for x, r in enumerate(rows):
        left, right, base = x - w / 2, x + w / 2, 0.0
        for value, front, side in ((r["a"], "#1E40AF", "#172554"), (max(r["b"], 0), "#38BDF8", "#0284C7")):
            if value <= 0:
                continue
            ax.bar(x, value, bottom=base, width=w, color=front, lw=0)
            ax.add_patch(Polygon([(right, base), (right + dx, base + dy), (right + dx, base + value + dy), (right, base + value)], fc=side, lw=0))
            base += value
        ax.add_patch(Polygon([(left, base), (left + dx, base + dy), (right + dx, base + dy), (right, base)], fc="#7DD3FC", lw=0))
        ax.annotate(r["label"], (x, base + dy), xytext=(0, 2), textcoords="offset points", ha="center", va="bottom", fontsize=6.5, color="#0F172A")
    ax.set_xlim(-0.6, len(rows) - 0.4)
    ax.set_ylim(0, top * 1.3)
    ax.set_xticks(range(len(rows)), [r["name"] for r in rows])
    _soft_axes(ax)
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for c in ("#1E40AF", "#38BDF8")], labels=bars["labels"],
              fontsize=6.5, frameon=False, loc="upper left", ncol=2)
    return _png(fig)


def returns_history(series: list[dict], title: str) -> bytes:
    """Historical return of each scheme over 1 / 3 / 5 / 10 years; a missing bar means the fund is younger than that."""
    fig, ax = plt.subplots(figsize=(5.2, 3.0))
    colours = ["#5BB031", "#F2A541", "#183883", "#C0657A"]
    width = 0.8 / len(series)
    names = ["1 Year", "3 Years", "5 Years", "10 Years"]
    for i, h in enumerate(series):
        vals = h["values"]
        ax.bar([x - 0.4 + width * (i + 0.5) for x in range(4)], [v or 0 for v in vals], width=width * 0.92,
               color=(colours + PALETTE)[i % 13], label=textwrap.shorten(h["name"], 34, placeholder="…"))
    ax.set_xticks(range(4), names, fontsize=7)
    ax.axhline(0, color=GREY, lw=0.6)
    ax.tick_params(axis="y", labelsize=7)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(fontsize=6, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2)
    ax.set_title(title, fontsize=8, color=NAVY)
    return _png(fig)

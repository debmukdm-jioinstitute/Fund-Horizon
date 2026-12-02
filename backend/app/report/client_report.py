"""Monthly client report: parse ANY uploaded statements/factsheets (CAS, Folio-Wise, Transaction-Wise,
ProAffluence MF Summary & Transaction, FundsIndia Web/OCR, PMS, Direct Equity, Excel, CSV, Word, HTML, OCR images),
calculate XIRR and all investment matrices, and render the Fund Horizon branded consolidated PDF.
Google Sans only (see CLAUDE.md)."""
from __future__ import annotations

import base64
import calendar
import hashlib
import html
import io
import math
import re
import threading
import time
import zipfile
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from reportlab import rl_config

from app.config.disclosures import ARN, DISCLOSURE_LINES, FIRM
from app.report.classify import classify_row
from app.report.fmt import xml_escape
from app.report.fonts import BODY_FONT, BOLD_FONT

LOGO_PATH = Path(__file__).resolve().parent / "assets" / "fund-horizon-logo.png"
LOGO_DARK_PATH = Path(__file__).resolve().parent / "assets" / "logo-header-dark.png"

_STMT_TTL = 6 * 3600

HEAT_PALETTE = ("#EA6B66", "#F39075", "#F9C77B", "#FDF2A0", "#D6EDB9", "#A7D89B", "#6CC283")


def heat_color(val: float | None, col_vals: list[float], invert: bool = False) -> str:
    """ValueMetrics / Fund Horizon 7-stop diverging heatmap colour (Red -> Amber -> Yellow -> Green)."""
    if val is None or not col_vals:
        return "#FFFFFF"
    clean = [float(x) for x in col_vals if x is not None and not math.isnan(float(x))]
    if not clean:
        return "#FFFFFF"
    lo, hi = min(clean), max(clean)
    if abs(hi - lo) < 1e-9:
        return "#D6EDB9" if val >= 0 else "#EA6B66"
    t = max(0.0, min(1.0, (float(val) - lo) / (hi - lo)))
    if invert:
        t = 1.0 - t
    idx = min(len(HEAT_PALETTE) - 1, int(round(t * (len(HEAT_PALETTE) - 1))))
    return HEAT_PALETTE[idx]


_STMT_SCHEMA = "CREATE TABLE IF NOT EXISTS client_report_files (id TEXT PRIMARY KEY, name TEXT NOT NULL, data BLOB NOT NULL, created_at REAL NOT NULL)"


def _decrypted(name: str, data: bytes, password: str) -> bytes:
    """An encrypted statement PDF is stored decrypted, so the password is never kept and the attachment survives a restart."""
    if not password or not data.startswith(b"%PDF"):
        return data
    try:
        from pypdf import PdfReader, PdfWriter

        rd = PdfReader(io.BytesIO(data))
        if not rd.is_encrypted or not rd.decrypt(password):
            return data
        w = PdfWriter()
        for pg in rd.pages:
            w.add_page(pg)
        out = io.BytesIO()
        w.write(out)
        return out.getvalue()
    except Exception:
        return data


def store_statement_blob(name: str, data: bytes, password: str = "") -> str:
    """Keep an uploaded statement (SQLite, 6 h) keyed by SHA-256 prefix so `/pdf` and `/push` can attach it, across restarts and deploys."""
    if not data:
        return ""
    fid = hashlib.sha256(data).hexdigest()[:24]
    try:
        from app.db import sqlite

        conn = sqlite.get_default_connection()
        try:
            with conn:
                conn.execute(_STMT_SCHEMA)
                conn.execute("DELETE FROM client_report_files WHERE created_at < ?", (time.time() - _STMT_TTL,))  # client statements must not linger
                conn.execute("INSERT OR REPLACE INTO client_report_files VALUES (?,?,?,?)", (fid, name[:200], _decrypted(name, data, password), time.time()))
        finally:
            conn.close()
    except Exception:
        return ""  # no store (e.g. Workers): the report just goes out without the attachment
    return fid


def load_statement_blob(fid: str) -> tuple[str, bytes, str] | None:
    if not fid or not re.fullmatch(r"[0-9a-f]{16,64}", fid):
        return None
    try:
        from app.db import sqlite

        conn = sqlite.get_default_connection()
        try:
            conn.execute(_STMT_SCHEMA)
            row = conn.execute("SELECT name, data FROM client_report_files WHERE id=? AND created_at >= ?", (fid, time.time() - _STMT_TTL)).fetchone()
        finally:
            conn.close()
        return (row["name"], bytes(row["data"]), "") if row else None
    except Exception:
        return None


ROW_FIELDS = ("invested", "investments", "div_reinv", "div_payout", "units", "nav", "value", "weight", "abs_ret", "ann_ret")
NOTES = [
    "Annualised Return is calculated on an Absolute basis for < 1 Year (marked †) and on an XIRR basis for >= 1 Year.",
    "Same-instalment index comparison invests each dated purchase into Nifty 50, Nifty 500 TRI, Nifty Midcap 150 TRI and Nifty Smallcap 250 TRI on the exact purchase date.",
    f"This Report is Strictly Private and confidential only for clients of {FIRM}. The Information given above is correct and to the best of our knowledge.",
]
_NUM = re.compile(r"^[₹(]?-?[\d,]*\d(?:\.\d+)?%?\)?$")
_FACTS = ("AUM", "NAV", "Expense Ratio", "Benchmark", "Exit Load", "Fund Manager", "Riskometer", "Inception Date", "Minimum Investment",
          "1 Year", "3 Year", "5 Year", "Since Inception", "Standard Deviation", "Sharpe Ratio", "Portfolio Turnover")


def _num(tok: str) -> float:
    t = tok.replace("₹", "").replace(",", "").replace("%", "").strip("()")
    return -float(t) if tok.startswith("(") else float(t)


def ind(v: float | None, d: int = 2) -> str:
    """Indian digit grouping: 3,23,64,866.08."""
    if v is None:
        return "-"
    i, _, f = f"{abs(v):.{d}f}".partition(".")
    if len(i) > 3:
        i = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", i[:-3]) + "," + i[-3:]
    return ("-" if v < 0 and float(f"{abs(v):.{d}f}") else "") + i + (f".{f}" if d else "")


# ---------- text extraction (text layer first, OCR fallback) ----------

_OCR_LOCK = threading.Lock()
_OCR_CACHE: dict[bytes, list] = {}  # same page OCR'd twice (text pass + FundsIndia box pass) or re-uploaded -> instant


def _ocr_raw(img: Any) -> list:
    try:
        import numpy as np
        from rapidocr_onnxruntime import RapidOCR
    except ImportError as e:  # pragma: no cover - optional heavy dependency
        raise ValueError("OCR engine not installed (pip install rapidocr-onnxruntime pypdfium2).") from e
    rgb = img.convert("RGB")
    key = hashlib.blake2b(rgb.tobytes(), digest_size=16).digest()
    global _OCR
    with _OCR_LOCK:  # one OCR at a time: the CPU is already saturated, and identical pages queued behind hit the cache
        if key in _OCR_CACHE:
            return _OCR_CACHE[key]
        _OCR = globals().get("_OCR") or RapidOCR()
        res, _ = _OCR(np.asarray(rgb))
        if len(_OCR_CACHE) >= 64:
            _OCR_CACHE.pop(next(iter(_OCR_CACHE)))
        _OCR_CACHE[key] = res or []
    return _OCR_CACHE[key]


def _ocr_boxes(img: Any) -> list[tuple[float, float, str]]:
    """(left x, centre y, text) per OCR box, in image pixels."""
    return [(b[0][0], (b[0][1] + b[3][1]) / 2, t) for b, t, _ in _ocr_raw(img)]


def _ocr_lines(img: Any) -> list[str]:
    res = _ocr_raw(img)
    boxes = sorted(((sum(p[1] for p in b) / 4, b[0][0], t, abs(b[3][1] - b[0][1])) for b, t, _ in (res or [])), key=lambda r: (r[0], r[1]))
    lines: list[list[tuple[float, str]]] = []
    ys: list[float] = []
    for y, x, t, h in boxes:
        if lines and abs(y - ys[-1]) < max(h, 8) * 0.6:
            lines[-1].append((x, t))
        else:
            lines.append([(x, t)])
            ys.append(y)
    return ["   ".join(t for _, t in sorted(ln)) for ln in lines]


_PDFIUM_LOCK = threading.Lock()


def render_pages(data: bytes, scale: float = 3, password: str = "") -> list:
    """PDF -> PIL pages. PDFium is not thread-safe, so rendering is serialised; OCR stays parallel."""
    import pypdfium2

    with _PDFIUM_LOCK:
        pdf = pypdfium2.PdfDocument(data, password=password or None)
        return [pdf[i].render(scale=scale).to_pil() for i in range(len(pdf))]


_IMG_EXT = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff")
_IMG_MAGIC = (b"\x89PNG", b"\xff\xd8\xff", b"GIF8", b"BM", b"II*\x00", b"MM\x00*")


def is_pdf(name: str, data: bytes) -> bool:
    if b"%PDF" in data[:1024]:
        return True
    # content wins over the extension: a .docx/.xlsx/image/text file renamed .pdf is not a PDF
    return name.lower().endswith(".pdf") and not data.startswith((b"PK", b"\xd0\xcf\x11\xe0", *_IMG_MAGIC)) and b"\x00" not in data[:512]


def is_image(name: str, data: bytes) -> bool:
    return name.lower().endswith(_IMG_EXT) or data.startswith(_IMG_MAGIC) or (data[:4] == b"RIFF" and data[8:12] == b"WEBP")


def _xml_text(xml: str) -> str:
    xml = re.sub(r"</(?:w:p|a:p|p|tr|div|br|li|h\d)\s*>|<(?:w:br|br)\s*/?>", "\n", xml)
    xml = re.sub(r"</(?:w:tc|td|th)\s*>", "   ", xml)
    return "\n".join(ln.strip() for ln in html.unescape(re.sub(r"<[^>]+>", "", xml)).splitlines() if ln.strip())


def _zip_text(name: str, data: bytes) -> str | None:
    """docx / pptx / odt / xlsx-as-zip -> text. None when the zip is not an office file."""
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        return None
    names = z.namelist()
    if "word/document.xml" in names:
        parts = ["word/document.xml"]
    elif any(n.startswith("ppt/slides/slide") for n in names):
        parts = sorted((n for n in names if re.match(r"ppt/slides/slide\d+\.xml$", n)), key=lambda n: int(re.findall(r"\d+", n)[0]))
    elif "content.xml" in names:  # OpenDocument
        parts = ["content.xml"]
    else:
        return None
    return "\n".join(_xml_text(z.read(n).decode("utf-8", "replace")) for n in parts)


def _sheet_text(data: bytes) -> str:
    import openpyxl

    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    return "\n".join("   ".join(str(c) for c in row if c is not None)
                     for ws in wb.worksheets for row in ws.iter_rows(values_only=True) if any(c is not None for c in row))


def _decode(name: str, data: bytes) -> str:
    for enc in ("utf-8-sig", "utf-16") if data[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig", "cp1252"):
        try:
            text = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ValueError(f"{name}: unsupported file type (not text, PDF, image, Word, Excel or PowerPoint).")
    if "\x00" in text[:2000] or sum(ch.isprintable() or ch in "\n\r\t" for ch in text[:4000]) < 0.9 * len(text[:4000]):
        raise ValueError(f"{name}: unsupported binary file type.")
    low = name.lower()
    if low.endswith((".csv", ".tsv")):
        import csv

        return "\n".join("   ".join(c.strip() for c in row if c.strip()) for row in csv.reader(io.StringIO(text), delimiter="\t" if low.endswith(".tsv") else ","))
    if low.endswith((".html", ".htm", ".xml")) or text.lstrip()[:15].lower().startswith(("<!doctype", "<html")):
        return _xml_text(re.sub(r"(?is)<(script|style)\b.*?</\1>", "", text))
    if low.endswith(".rtf") or text.startswith("{\\rtf"):
        return re.sub(r"\\[a-z]+-?\d* ?|[{}]", "", text.replace("\\par", "\n"))
    return text  # .md .txt .json .log and anything else that is plain text


def extract_text(name: str, data: bytes) -> str:
    """Any supported upload -> text. PDF: text layer, else OCR. Image: OCR. Word/Excel/PowerPoint/CSV/HTML/Markdown/plain text: read directly."""
    if not data:
        raise ValueError(f"{name}: the file is empty.")
    if is_image(name, data) and not is_pdf(name, data):
        from PIL import Image

        try:
            return "\n".join(_ocr_lines(Image.open(io.BytesIO(data))))
        except ValueError:
            raise
        except Exception as e:
            raise ValueError(f"{name}: not a readable image ({e}).") from e
    if not is_pdf(name, data):
        if data.startswith(b"PK"):
            if name.lower().endswith((".xlsx", ".xlsm")) or b"xl/" in data[:4096] + data[-4096:]:
                try:
                    return _sheet_text(data)
                except Exception as e:
                    raise ValueError(f"{name}: not a readable Excel file ({e}).") from e
            text = _zip_text(name, data)
            if text is None:
                raise ValueError(f"{name}: unsupported archive (expected .docx, .xlsx or .pptx).")
            return text
        if data.startswith(b"\xd0\xcf\x11\xe0"):  # legacy OLE: .xls / .doc / .ppt
            if name.lower().endswith(".xls"):
                try:
                    import pandas as pd

                    return "\n".join("   ".join(str(c) for c in r if str(c) != "nan") for df in pd.read_excel(io.BytesIO(data), sheet_name=None, header=None).values() for r in df.values.tolist())
                except Exception as e:
                    raise ValueError(f"{name}: old .xls could not be read ({e}); save it as .xlsx and retry.") from e
            raise ValueError(f"{name}: old Word/PowerPoint format; save it as .docx/.pptx or PDF and retry.")
        return _decode(name, data)
    from app.backoffice.valuation import ingestion as ing
    from app.backoffice.valuation.canonical import ExtractionError

    try:
        pages = ing.read_pdf_pages(data, "", "layout")  # cached: the parsers read the same upload again
    except ExtractionError as e:
        if e.code == "password_required":
            raise ValueError(f"{name}: the PDF is password-protected; remove the password and retry.") from e
        raise ValueError(f"{name}: not a readable PDF ({e}).") from e
    except Exception as e:
        raise ValueError(f"{name}: not a readable PDF ({type(e).__name__}: {e}).") from e
    if len("".join(pages).strip()) >= 80:
        return "\n".join(pages)
    try:
        import pypdfium2  # noqa: F401
    except ImportError as e:  # pragma: no cover
        raise ValueError(f"{name}: scanned PDF needs OCR (pip install pypdfium2 rapidocr-onnxruntime).") from e
    return "\n".join("\n".join(ls) for ls in map(_ocr_lines, render_pages(data)))


# ---------- parsing ----------

def _trailing_numbers(tokens: list[str], n: int) -> list[str] | None:
    tail = tokens[-n:]
    return tail if len(tail) == n and len(tokens) > n and all(_NUM.match(t) for t in tail) else None


_CW_ROW = re.compile(r"^(\d{1,2} [A-Z][a-z]{2} \d{4}) (\S+)((?: -?[\d,]+\.?\d*){12})$")
_CW_HDR = re.compile(r"^(?P<name>.+?) # ISIN: (?P<isin>\S*) # Folio: (?P<folio>.+?) # NAV Date: (?P<nav>\d{1,2} [A-Z][a-z]{2} \d{2,4})")
_CW_TOT = re.compile(r"^Total((?: -?[\d,]+\.?\d*){11})$")


def parse_client_wise(text: str) -> dict[str, Any] | None:
    """Prudent CAS 'Client Wise Valuation Report': per-investor sections of '<scheme> # ISIN # Folio' headers, dated purchase
    rows (Tran Date, Type, Pur Amt, Div Rein, Pur NAV, Units, Curr NAV, Curr Amt, Div Amt, Days, GL ST, GL LT, Ret ABS, Ret CAGR)
    and a Total line, with a family summary on page 1. None when the text is not that layout."""
    if "Client Wise Valuation Report" not in text or "Tran Date" not in text:
        return None
    from app.backoffice.valuation import ingestion as ing

    flat = re.sub(r"\s+", " ", text)
    nm = re.search(r"Client Wise Valuation Report of (.+?) as on (\d{1,2} [A-Z][a-z]{2} \d{4})", flat)
    amt = lambda label: (m := re.search(rf"{label} (-?[\d,]+\.\d+)", flat)) and _num(m.group(1))  # noqa: E731
    xr = re.search(r"XIRR-Since Beginning .*?(-?\d+\.\d+)%", flat)
    rows: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    for ln in text.splitlines():
        ln = re.sub(r"\s+", " ", ln).strip()
        if m := _CW_HDR.match(ln):
            cur = {"name": m.group("name").strip(), "isin": m.group("isin"), "folio": m.group("folio").strip(), "nav_date": ing.parse_date(re.sub(r" (\d{2})$", r" 20\1", m.group("nav"))) or "", "tx": [], "cagr": 0.0}
            rows.append(cur)
        elif cur is not None and (m := _CW_ROW.match(ln)):
            v = [_num(x) for x in m.group(3).split()]
            cur["tx"].append({"date": ing.parse_date(m.group(1)), "pur": v[0], "div_reinv": v[1], "units": v[3], "cnav": v[4], "val": v[5], "div_pay": v[6], "days": int(v[7])})
        elif cur is not None and (m := _CW_TOT.match(ln)):
            cur["cagr"] = _num(m.group(1).split()[-1])
    out_rows = []
    for r in rows:
        tx = [t for t in r["tx"] if t["date"]]
        if not tx:
            continue
        inv, dr = round(sum(t["pur"] for t in tx), 2), round(sum(t["div_reinv"] for t in tx), 2)
        dates = sorted(t["date"] for t in tx)
        out_rows.append(_make_row(
            name=r["name"], folio=r["folio"], isin=r["isin"], invested=inv, investments=round(inv - dr, 2), div_reinv=dr,
            div_payout=round(sum(t["div_pay"] for t in tx), 2), units=round(sum(t["units"] for t in tx), 4), nav=tx[-1]["cnav"],
            value=round(sum(t["val"] for t in tx), 2), ann_ret=r["cagr"], from_date=dates[0], to_date=dates[-1],
            days=max(t["days"] for t in tx), inst=str(len(tx)),
            flows=[(t["date"], t["pur"]) for t in tx if t["pur"] > 0], lots=[(t["date"], t["units"]) for t in tx if t["units"]],
            nav_date=r["nav_date"],
        ))
    if not out_rows:
        return None
    return {"client": {"name": nm.group(1).strip() if nm else "", "date": nm.group(2) if nm else ""}, "rows": out_rows,
            "xirr": float(xr.group(1)) if xr else None, "reported_invested": amt("Invested Amount"), "reported_value": amt("Current Amount")}


def parse_statement(text: str) -> dict[str, Any] | None:
    """Folio-wise or Transaction-wise valuation table -> client header + rows. None when no fund rows are found."""
    lines = [ln.rstrip() for ln in text.splitlines() if ln.strip()]
    head = "\n".join(lines[:16])
    title_i = next((i for i, ln in enumerate(lines) if "valuation report" in ln.lower()), -1)
    name = re.split(r"\s{2,}", lines[title_i + 1].strip())[0] if title_i >= 0 and title_i + 1 < len(lines) else ""
    date = re.search(r"\b\d{1,2}\s?[A-Z][a-z]{2}\s?\d{4}\b", head)
    arn, phone = re.search(r"ARN[:\s]*(\d+)", head), re.search(r"Phone[:\s]*(\d{8,})", head)
    client_hdr = {
        "name": name, "date": date.group(0) if date else "",
        "arn": arn.group(1) if arn else ARN.replace("ARN ", ""),
        "phone": phone.group(1) if phone else "",
    }

    # 1. Check for 'Portfolio Valuation Report - Transaction Wise' (per-scheme section headers + dated purchase rows + Sub Total)
    if "Transaction Wise" in head or re.search(r"Unrealised\s+Gain\s*/\s*\(Loss\)\s*:\s*₹", text):
        from app.backoffice.valuation.layouts import _TX_WISE_HDR, _TX_WISE_ROW, _TX_WISE_SUB, tx_xirr as _xv

        tx_rows: list[dict[str, Any]] = []
        kpi_m = re.search(r"ANNUALISED\s+RETURN\s*\(XIRR\)\s*(?:\n|\s)+(-?[\d.]+)%", text[:2500], re.I)
        tx_xirr = float(kpi_m.group(1)) if kpi_m else None
        if tx_xirr is None:
            flat_head = re.sub(r"\s+", " ", head)
            m_flat = re.search(r"ANNUALISED RETURN \(XIRR\).*?(-?[\d.]+)%", flat_head)
            if m_flat:
                all_pcts = re.findall(r"(-?[\d.]+)%", flat_head[flat_head.find("INVESTED AMOUNT"):])
                if len(all_pcts) >= 2:
                    tx_xirr = float(all_pcts[1])
                else:
                    tx_xirr = float(m_flat.group(1))
        cur_sec: dict[str, Any] | None = None
        secs: list[dict[str, Any]] = []
        for ln in lines:
            s_ln = ln.strip()
            if m := _TX_WISE_HDR.match(s_ln):
                cur_sec = {"name": re.sub(r"\s+", " ", m.group("name")).strip(), "abs_ret": _num(m.group("abs")),
                           "ann_ret": _xv(m.group("xirr")) or 0.0, "rows": [], "sub": None}
                secs.append(cur_sec)
            elif (m := _TX_WISE_ROW.match(s_ln)) and cur_sec is not None:
                cur_sec["rows"].append({
                    "folio": m.group("folio"), "inv": _num(m.group("inv")), "date": m.group("date"),
                    "div_reinv": _num(m.group("div_reinv")), "bal": _num(m.group("bal")), "days": int(m.group("days")),
                    "cnav": _num(m.group("cnav")), "val": _num(m.group("val")),
                })
            elif (m := _TX_WISE_SUB.match(s_ln)) and cur_sec is not None:
                cur_sec["sub"] = {"inv": _num(m.group("inv")), "val": _num(m.group("val")),
                                  "abs_ret": _num(m.group("abs")), "ann_ret": _xv(m.group("xirr")) or 0.0}
        from app.backoffice.valuation import ingestion as ing
        for sec in secs:
            r_list = sec["rows"]
            if not r_list:
                continue
            sub = sec["sub"]
            # Invested Amount already reconciles to the Sub Total, so it is A+B. The "Dividend Reinvested" cell is only a real
            # split when it is below the row's amount; the provider repeats the amount in it for some old rows (not a dividend).
            div_reinv = round(sum(r["div_reinv"] for r in r_list if 0 < r["div_reinv"] < r["inv"]), 2)
            invested = sub["inv"] if sub else round(sum(r["inv"] for r in r_list), 2)
            investments = round(invested - div_reinv, 2)
            value = sub["val"] if sub else round(sum(r["val"] for r in r_list), 2)
            flows = [(ing.parse_date(r["date"]), round(r["inv"], 2)) for r in r_list if ing.parse_date(r.get("date")) and r["inv"] > 0]
            lots, run_bal = [], {}  # "Balance Units" is the running balance per folio, so each lot is the change in balance
            for r in sorted((x for x in r_list if ing.parse_date(x.get("date"))), key=lambda x: ing.parse_date(x["date"])):
                delta = r["bal"] - run_bal.get(r["folio"], 0.0)
                run_bal[r["folio"]] = r["bal"]
                if abs(delta) > 1e-9:
                    lots.append((ing.parse_date(r["date"]), round(delta, 4)))
            dates = sorted(d for d, _ in flows if d)
            max_days = max((r.get("days") or 0 for r in r_list if r["inv"] > 0), default=0)  # zero-cost rows (units credited years earlier) do not start the holding
            tx_rows.append({
                "name": sec["name"], "folio": r_list[-1]["folio"],
                "invested": invested, "investments": investments, "div_reinv": div_reinv, "div_payout": 0.0,
                "units": r_list[-1]["bal"], "nav": r_list[-1]["cnav"], "value": value,
                "weight": 0.0, "abs_ret": sec["abs_ret"], "ann_ret": sec["ann_ret"],
                "from_date": dates[0] if dates else "", "to_date": (dates[0] if len(dates) == 1 else dates[-1]) if dates else "",
                "days": max_days or None, "inst": str(len(flows)) if flows else "",
                "flag": "†" if (0 < max_days < 365 or sec["ann_ret"] == 0.0 and abs(sec["abs_ret"]) > 0) else "",
                "flows": [[d, a] for d, a in flows],
                "lots": [[d, u] for d, u in lots],
            })
        if tx_rows:
            tot_v = sum(r["value"] for r in tx_rows)
            for r in tx_rows:
                r["weight"] = round(r["value"] / tot_v * 100, 2) if tot_v else 0.0
            # the provider's banner is the source of truth: its Invested Amount can differ from the sum of its scheme Sub Totals
            ban = re.findall(r"₹\s*(-?[\d,]+(?:\.\d+)?)", re.sub(r"\s+", " ", text[:2500]).split("INVESTED AMOUNT", 1)[-1])[:2]  # invested, current value
            return {"client": client_hdr, "xirr": tx_xirr, "rows": tx_rows,
                    "reported_invested": _num(ban[0]) if len(ban) == 2 else None, "reported_value": _num(ban[1]) if len(ban) == 2 else None}

    # 2. Check for ProAffluence 'MF Summary Report'
    if "MF Summary Report" in text and "|" in text:
        pa_rows: list[dict[str, Any]] = []
        pa_xirr = None
        if g := re.search(r"Grand\s+total[^\n₹]*₹\s*([^\n]+)", text, re.I):
            g_nums = [_num(t) for t in re.findall(r"-?[\d,]+(?:\.\d+)?", g.group(1))]
            if len(g_nums) >= 6:
                pa_xirr = g_nums[5]
        elif g_multi := re.search(r"Grand\s+total([\s\S]{1,220})", text, re.I):
            g_nums = [_num(t) for t in re.findall(r"-?\d[\d,]*(?:\.\d+)?", g_multi.group(1))]
            if len(g_nums) >= 6:
                pa_xirr = g_nums[5]
        c_m = re.search(r"^[ \t]*([A-Za-z][A-Za-z .]{2,50}?)\s*\(([A-Z]{5}\d{4}[A-Z])\)", text, re.M)
        on_m = re.search(r"Report\s+as\s+on:?\s*(\d{1,2}-[A-Za-z]{3}-\d{4})", text, re.I)
        from app.backoffice.valuation import ingestion as ing
        hdr_re = re.compile(r"^\s*(?P<name>.+?\S)\s*\|\s*(?P<folio>[A-Za-z0-9/\-]+)\s*\|\s*(?P<holder>[A-Za-z][A-Za-z .]+?)\s*$")
        for idx, ln in enumerate(lines):
            hm = hdr_re.match(ln)
            if not hm:
                continue
            block = lines[idx + 1 : min(len(lines), idx + 5)]
            fig_ln = next((b for b in block if "₹" in b), None)
            if not fig_ln:
                continue
            pre, post = fig_ln.split("₹", 1)
            all_dates = [ing.parse_date(d) for b in block[: block.index(fig_ln) + 1] for d in re.findall(r"\b\d{1,2}[-/]\d{1,2}[-/]\d{4}\b", b)]
            all_dates = [d for d in all_dates if d]
            pre_dates = [ing.parse_date(d) for d in re.findall(r"\b\d{1,2}[-/]\d{1,2}[-/]\d{4}\b", pre)]
            pre_dates = [d for d in pre_dates if d]
            start_iso = pre_dates[-1] if pre_dates else (min(all_dates) if len(all_dates) >= 2 else "")
            pre_clean = re.sub(r"\b\d{1,2}[-/]\d{1,2}[-/]\d{4}\b", " ", pre)
            p_nums = [_num(t) for t in re.findall(r"\d[\d,]*(?:\.\d+)?", pre_clean)]
            post_nums = [_num(t) for t in re.findall(r"-?[\d,]+(?:\.\d+)?", post)]
            if len(post_nums) >= 2 and p_nums:
                inv, val = post_nums[0], post_nums[1]
                div_pay = post_nums[4] if len(post_nums) >= 5 else 0.0
                ann = post_nums[5] if len(post_nums) >= 6 else 0.0
                days = int(post_nums[6]) if len(post_nums) >= 7 and post_nums[6] > 0 else None
                nav_v = p_nums[0] if len(p_nums) >= 2 else (_num(block[0]) if block and block[0] != fig_ln and _NUM.match(block[0].strip()) else p_nums[0])
                pa_rows.append({
                    "name": hm.group("name").strip(), "folio": hm.group("folio").strip(),
                    "invested": inv, "investments": inv, "div_reinv": 0.0, "div_payout": div_pay,
                    "units": p_nums[-1], "nav": nav_v, "value": val,
                    "weight": 0.0, "abs_ret": post_nums[3] if len(post_nums) >= 4 else 0.0, "ann_ret": ann,
                    "from_date": start_iso or "", "to_date": "", "days": days,
                    "flag": "†" if days is not None and 0 < days < 365 else "",
                    "flows": [[start_iso, inv]] if start_iso and inv > 0 else [],
                })
        if pa_rows:
            tot_v = sum(r["value"] for r in pa_rows)
            for r in pa_rows:
                r["weight"] = round(r["value"] / tot_v * 100, 2) if tot_v else 0.0
            return {
                "client": {
                    **client_hdr,
                    "name": client_hdr["name"] or (c_m.group(1).strip() if c_m else ""),
                    "date": client_hdr["date"] or (on_m.group(1).replace("-", " ") if on_m else ""),
                },
                "xirr": pa_xirr, "rows": pa_rows,
            }

    # 3. Folio-wise valuation table (10 trailing numeric columns per S.No row)
    rows: list[dict[str, Any]] = []
    xirr = None
    for ln in lines:
        tok = ln.split()
        if re.match(r"(?i)^grand\s+total", ln.strip()):
            tail = [t for t in tok if _NUM.match(t)]
            xirr = _num(tail[-1]) if len(tail) >= 2 else None
            break
        nums = _trailing_numbers(tok, len(ROW_FIELDS))
        if nums and tok[0].isdigit():
            rows.append({"name": " ".join(tok[1:-len(ROW_FIELDS) - 1]), "folio": tok[-len(ROW_FIELDS) - 1], **dict(zip(ROW_FIELDS, map(_num, nums)))})
        elif rows and sum(bool(_NUM.match(t)) for t in tok) < 3 and not re.search(r"(?i)s\.?\s*no|fund name|folio|invested|\(a\s*\+|current|note", ln):
            rows[-1]["name"] += " " + " ".join(tok)  # wrapped fund name
    if not rows:
        return None
    return {"client": client_hdr, "xirr": xirr, "rows": rows}


def parse_factsheet(name: str, text: str) -> dict[str, Any] | None:
    items = []
    for label in _FACTS:
        m = re.search(rf"(?im)^\s*{re.escape(label)}\b[^\S\n]*[:\-]?[^\S\n]*(\S[^\n]{{0,60}})$", text)
        if m:
            items.append({"label": label, "value": re.sub(r"\s{2,}", "  ", m.group(1).strip())})
    title = next((ln.strip() for ln in text.splitlines() if re.search(r"(?i)fund|portfolio|pms|strategy", ln) and len(ln.strip()) < 90), name)
    return {"source": title, "items": items} if items else None


def _fmt_date(s: str | None) -> str:
    if not s:
        return ""
    from app.backoffice.valuation import ingestion as ing
    iso = ing.parse_date(s)
    if iso:
        try:
            return date.fromisoformat(iso).strftime("%d %b %Y")
        except ValueError:
            pass
    return str(s).strip()


def _iso_date(s: str | None) -> str:
    if not s:
        return ""
    from app.backoffice.valuation import ingestion as ing
    return ing.parse_date(s) or ""


def _dur(a: date, b: date, short: bool = False) -> str:
    """Calendar duration a -> b as years, months, days (16 Nov 1998 -> 27 Nov 2026 = 28 years, 0 months, 11 days)."""
    def add(n: int) -> date:  # a + n months, day clamped to the month end (31 Jan + 1 month = 29 Feb in a leap year)
        t = a.year * 12 + a.month - 1 + n
        return date(t // 12, t % 12 + 1, min(a.day, calendar.monthrange(t // 12, t % 12 + 1)[1]))

    n = (b.year - a.year) * 12 + b.month - a.month
    while n > 0 and add(n) > b:
        n -= 1
    y, m, d = n // 12, n % 12, (b - add(n)).days
    if short:
        return f"{y}y {m}m {d}d"
    u = lambda n, w: f"{n} {w}{'' if n == 1 else 's'}"  # noqa: E731
    return f"{u(y, 'year')}, {u(m, 'month')}, {u(d, 'day')}"


def _period_label(from_d: str, to_d: str, days: int | None = None, inst: str = "") -> str:
    f_iso = _iso_date(from_d) or (from_d if re.fullmatch(r"\d{4}-\d{2}", from_d or "") else "")
    t_iso = _iso_date(to_d) or (to_d if re.fullmatch(r"\d{4}-\d{2}", to_d or "") else "")
    mon = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
    def ym(x: str) -> str:
        if len(x) >= 7 and x[:4].isdigit() and x[5:7].isdigit():
            m = int(x[5:7])
            if 1 <= m <= 12:
                return f"{mon[m - 1]}-{x[2:4]}"
        return x
    base = ""
    if f_iso and t_iso:
        if f_iso[:7] == t_iso[:7]:
            base = f"{ym(f_iso)} (one-time)" if inst in ("", "1") else f"{ym(f_iso)} ({inst} inst.)"
        else:
            base = f"{ym(f_iso)} – {ym(t_iso)}"
    elif f_iso:
        base = f"Since {ym(f_iso)}"
    if days and days > 0:
        f_full = re.fullmatch(r"\d{4}-\d{2}-\d{2}", f_iso or "")
        yrs = _dur(date.fromisoformat(f_iso), date.fromisoformat(f_iso) + timedelta(days=days), True) if f_full else (f"{days / 365.25:.1f} yrs" if days >= 365 else f"{days}d")
        base = f"{base} · {yrs}" if base else yrs
    return base


def _make_row(
    name: str,
    folio: str = "",
    invested: float = 0.0,
    investments: float | None = None,
    div_reinv: float = 0.0,
    div_payout: float = 0.0,
    units: float = 0.0,
    nav: float = 0.0,
    value: float = 0.0,
    ann_ret: float = 0.0,
    *,
    isin: str | None = None,
    code: str | None = None,
    asset_class: str = "Mutual Fund",
    category: str = "",
    from_date: str = "",
    to_date: str = "",
    days: int | None = None,
    inst: str = "",
    flag: str = "",
    flows: list | None = None,
    source_file: str = "",
    lots: list | None = None,
    nav_date: str = "",
) -> dict[str, Any]:
    inv = round(float(invested or 0.0), 2)
    val = round(float(value or 0.0), 2)
    invs = round(float(investments if investments is not None else inv - float(div_reinv or 0.0)), 2)
    abs_r = round((val / inv - 1) * 100, 2) if inv > 0 else 0.0
    return {
        "name": str(name or "").strip(),
        "folio": str(folio or "-").strip() or "-",
        "isin": isin or None,
        "code": str(code).strip() if code else None,
        "asset_class": asset_class or "Mutual Fund",
        "category": category or "",
        "invested": inv,
        "investments": invs,
        "div_reinv": round(float(div_reinv or 0.0), 2),
        "div_payout": round(float(div_payout or 0.0), 2),
        "units": round(float(units or 0.0), 4),
        "nav": round(float(nav or 0.0), 4),
        "value": val,
        "weight": 0.0,
        "abs_ret": abs_r,
        "ann_ret": round(float(ann_ret or 0.0), 2),
        "from_date": str(from_date or ""),
        "to_date": str(to_date or ""),
        "days": int(days) if days and days > 0 else None,
        "inst": str(inst or ""),
        "period": _period_label(str(from_date or ""), str(to_date or ""), int(days) if days and days > 0 else None, str(inst or "")),
        "flag": flag if flag in ("†", "*") else "",
        "flows": [[str(d), round(float(a), 2)] for d, a in (flows or []) if d and a],
        "source_file": str(source_file or ""),
        "nav_date": str(nav_date or ""),
        "lots": [[str(d), round(float(u), 4)] for d, u in (lots or []) if d and u],  # (date, units) per purchase lot, when the statement gives them
    }


def _classify_asset_group(asset_class: str, category: str) -> str:
    ac = (asset_class or "").lower()
    cat = (category or "").lower()
    if "pms" in ac or "pms" in cat:
        return "PMS Strategies"
    if "direct equity" in ac or "direct equity" in cat or ac == "equity":
        return "Direct Equity"
    if any(k in cat for k in ("hybrid", "balanced", "multi asset", "arbitrage", "equity savings", "liquid", "overnight", "money market", "bond", "gilt", "debt", "banking", "duration", "gold", "silver", "commodity")):
        return "Hybrid, Debt & Commodity Schemes"
    return "Equity Schemes"


def _ym_short(ym: str) -> str:
    mon = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
    if len(ym) >= 7 and ym[:4].isdigit() and ym[5:7].isdigit():
        m = int(ym[5:7])
        if 1 <= m <= 12:
            return f"{mon[m - 1]}'{ym[2:4]}"
    return ym


def build_report_charts(data: dict[str, Any]) -> dict[str, str]:
    """Render 4 analytical charts in Google Sans via matplotlib and return base64 PNG strings."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.ticker import FuncFormatter

        import app.report.fonts  # noqa: F401
        from app.report.fmt import short_inr
    except Exception:
        return {}

    mat = data.get("matrices") or {}
    cat_alloc = mat.get("category_allocation") or []
    cmp_ = mat.get("compare") or {}
    m_trend = mat.get("monthly_trend") or []
    rows = data.get("rows") or []
    out: dict[str, str] = {}

    def _to_b64(fig) -> str:
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        return base64.b64encode(buf.getvalue()).decode("ascii")

    # 1. Category-wise Invested vs Current Value Horizontal Bar Chart
    if cat_alloc:
        top_cats = cat_alloc[:8]
        fig, ax = plt.subplots(figsize=(5.4, 2.7))
        ys = list(range(len(top_cats)))
        inv_vals = [c["invested"] for c in top_cats]
        cur_vals = [c["value"] for c in top_cats]
        ax.barh([y + 0.18 for y in ys], inv_vals, height=0.34, color="#6C8EAD", label="Invested Capital")
        ax.barh([y - 0.18 for y in ys], cur_vals, height=0.34, color="#006F64", label="Current Value")
        ax.set_yticks(ys, [c["name"][:24] for c in top_cats], fontsize=7.5)
        ax.invert_yaxis()
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: short_inr(v)))
        ax.tick_params(axis="x", labelsize=7)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="x", color="#E8EEFB", lw=0.6)
        ax.set_axisbelow(True)
        span = max(cur_vals + inv_vals + [1.0])
        for y, c in zip(ys, top_cats):
            ax.text(max(c["value"], c["invested"]) + span * 0.015, y - 0.18, f"{c['abs_ret']:+.1f}%", va="center", fontsize=6.8, fontweight="bold", color="#147A3D" if c["abs_ret"] >= 0 else "#B42318")
        ax.set_xlim(0, span * 1.18)
        ax.legend(fontsize=7, frameon=False, loc="lower right")
        ax.set_title("Category-Wise Invested Capital vs Current Market Value", fontsize=8.8, fontweight="bold", color="#0B2545")
        out["category_valuation"] = _to_b64(fig)

    # 2. Portfolio Allocation Donut Chart
    if cat_alloc:
        top_d = cat_alloc[:7]
        other_v = sum(c["value"] for c in cat_alloc[7:])
        items = [(c["name"][:22], c["weight"]) for c in top_d if c["value"] > 0]
        if other_v > 0 and sum(c["value"] for c in cat_alloc) > 0:
            items.append(("Other", other_v / sum(c["value"] for c in cat_alloc) * 100))
        if items:
            palette = ["#0B2545", "#006F64", "#2E9E44", "#2F6FDE", "#F2A541", "#6C8EAD", "#8E5572", "#98C1D9"]
            fig, ax = plt.subplots(figsize=(5.0, 2.7))
            wedges, _ = ax.pie([v for _, v in items], colors=palette[:len(items)], startangle=90, wedgeprops=dict(width=0.42, edgecolor="white"))
            ax.legend(wedges, [f"{n} ({v:.1f}%)" for n, v in items], loc="center left", bbox_to_anchor=(0.95, 0.5), frameon=False, fontsize=7.2)
            ax.set(aspect="equal")
            ax.set_title("Portfolio Allocation by Category (%)", fontsize=8.8, fontweight="bold", color="#0B2545")
            out["allocation_donut"] = _to_b64(fig)

    # 3. Portfolio XIRR vs 4 Nifty Indices Bar Chart
    idx_tots = cmp_.get("index_totals") or {}
    if idx_tots:
        p_xirr = float(cmp_.get("portfolio_xirr") if cmp_.get("portfolio_xirr") is not None else (data.get("xirr") or 0.0))
        bars = [("Your Portfolio", p_xirr, "#147A3D" if p_xirr >= 0 else "#B42318")]
        for ik, ilbl in (("n50", "Nifty 50"), ("n500", "Nifty 500 TRI"), ("mid150", "Nifty Midcap 150 TRI"), ("small250", "Nifty Smallcap 250 TRI")):
            if ik in idx_tots and idx_tots[ik].get("idx") is not None:
                bars.append((ilbl, float(idx_tots[ik]["idx"]), "#0B2545"))
        fig, ax = plt.subplots(figsize=(5.4, 2.6))
        ys = list(range(len(bars)))
        vals = [b[1] for b in bars]
        ax.barh(ys, vals, height=0.52, color=[b[2] for b in bars])
        ax.set_yticks(ys, [b[0] for b in bars], fontsize=7.5)
        ax.invert_yaxis()
        ax.axvline(0, color="#5B6577", lw=0.7)
        ax.grid(axis="x", color="#E8EEFB", lw=0.6)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        span = max([abs(v) for v in vals] + [1.0])
        for i, v in enumerate(vals):
            ax.text(v + (span * 0.02 if v >= 0 else -span * 0.02), i, f"{v:.2f}%", va="center", ha="left" if v >= 0 else "right", fontsize=7.2, fontweight="bold", color="#1B2333")
        ax.set_xlim(min(0.0, min(vals)) - span * 0.18, max(0.0, max(vals)) + span * 0.22)
        ax.tick_params(axis="x", labelsize=7)
        ax.set_title("Same-Instalment Return: Portfolio vs 4 Nifty Indices (% p.a.)", fontsize=8.8, fontweight="bold", color="#0B2545")
        out["benchmark_bars"] = _to_b64(fig)

    # 4. Monthly / Period Cash-Flow & Cumulative Investment Trend OR Top Holdings Return Chart
    if len(m_trend) >= 2:
        pts = m_trend[-12:]
        fig, ax1 = plt.subplots(figsize=(5.4, 2.6))
        xs = list(range(len(pts)))
        net_flows = [p["net_inflow"] for p in pts]
        cum_inv = [p["cum_invested"] for p in pts]
        ax1.bar(xs, net_flows, width=0.48, color=["#6CC283" if v >= 0 else "#EA6B66" for v in net_flows], label="Net Period Inflow")
        ax1.set_xticks(xs, [p["month"] for p in pts], rotation=30, ha="right", fontsize=6.5)
        ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, _: short_inr(v)))
        ax1.tick_params(axis="y", labelsize=6.8)
        ax1.spines[["top"]].set_visible(False)
        ax2 = ax1.twinx()
        ax2.plot(xs, cum_inv, color="#0B2545", lw=1.8, marker="o", markersize=3.2, label="Cumulative Invested")
        ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, _: short_inr(v)))
        ax2.tick_params(axis="y", labelsize=6.8)
        ax2.spines[["top"]].set_visible(False)
        ax1.set_title("Period Investment Cash-Flow & Cumulative Capital Trend", fontsize=8.8, fontweight="bold", color="#0B2545")
        out["trend_or_alpha"] = _to_b64(fig)
    elif rows:
        top_r = sorted(rows, key=lambda r: -float(r.get("value") or 0.0))[:8]
        fig, ax = plt.subplots(figsize=(5.4, 2.6))
        ys = list(range(len(top_r)))
        rets = [float(r.get("ann_ret") or r.get("abs_ret") or 0.0) for r in top_r]
        ax.barh(ys, rets, height=0.52, color=["#2E9E44" if v >= 12 else ("#F2A541" if v >= 0 else "#C0392B") for v in rets])
        ax.set_yticks(ys, [str(r.get("name") or "")[:24] for r in top_r], fontsize=7.2)
        ax.invert_yaxis()
        ax.axvline(0, color="#5B6577", lw=0.7)
        ax.grid(axis="x", color="#E8EEFB", lw=0.6)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        span = max([abs(v) for v in rets] + [1.0])
        for i, v in enumerate(rets):
            ax.text(v + (span * 0.02 if v >= 0 else -span * 0.02), i, f"{v:.2f}%", va="center", ha="left" if v >= 0 else "right", fontsize=7.0, fontweight="bold")
        ax.set_xlim(min(0.0, min(rets)) - span * 0.18, max(0.0, max(rets)) + span * 0.22)
        ax.tick_params(axis="x", labelsize=7)
        ax.set_title("Top Holdings Return Profile (% p.a. / Abs)", fontsize=8.8, fontweight="bold", color="#0B2545")
        out["trend_or_alpha"] = _to_b64(fig)

    return out


def _real_date(d: str) -> bool:
    try:
        date.fromisoformat(d)
        return True
    except ValueError:
        return False


def enrich_and_compute_matrices(data: dict[str, Any]) -> dict[str, Any]:
    """Match rows against AMFI/FH universe, calculate exact XIRR from dated cash flows (or implied dates),
    and compute all investment matrices (4-index Nifty matrix, SEBI benchmark matrix, capture/drawdown, asset/category allocation, stress tests)."""
    from app.api import portfolio_review as pr_api
    from app.backoffice import portfolio_screen
    from app.backoffice.analytics.pms_math import calculate_xirr
    from app.engine import cas

    rows = data.get("rows") or []
    client = data.get("client") or {}
    val_iso = _iso_date(client.get("date")) or date.today().isoformat()
    try:
        val_d = date.fromisoformat(val_iso)
    except ValueError:
        val_d = date.today()
        val_iso = val_d.isoformat()
    if client.get("date") and (not _iso_date(client["date"]) or val_d > date.today()):  # unreadable or future report date: use today, say so
        data.setdefault("warnings", []).append(f"Report date '{client['date']}' is not a valid past date; today's date is used.")
        val_d, val_iso, client["date"] = date.today(), date.today().isoformat(), ""
    if not client.get("date"):
        client["date"] = val_d.strftime("%d %b %Y")

    try:
        frame = pr_api._frame()
        lookups = pr_api._build_lookups(frame)
    except Exception:
        frame = None
        lookups = ({}, {}, {"Direct": [], "Regular": [], "All": []})

    all_dated_flows: list[tuple[str, float]] = []
    mf_holdings: list[dict[str, Any]] = []
    earliest_date: str | None = None
    latest_date: str = val_iso
    dated_rows = no_flow_rows = 0  # non-PMS holdings with / without real dated transactions

    for idx, r in enumerate(rows, 1):
        r.setdefault("asset_class", "Mutual Fund")
        # Classify every row once (mutual fund / PMS / direct equity) from identifiers, wording and the APMI registry.
        r["asset_class"], prov = classify_row(r, (lambda x, i=idx: bool(lookups[0]) and pr_api._match_scheme(x.get("name") or "", x.get("isin"), x.get("code"), lookups, i)[1] in ("exact_code", "exact_isin", "matched_name")))
        if r["asset_class"] == "PMS":
            r["provider"] = r.get("provider") or prov or ""
            r["category"] = "PMS Strategy"
        r.setdefault("category", "")
        r.setdefault("isin", None)
        r.setdefault("code", None)
        r.setdefault("from_date", "")
        r.setdefault("to_date", "")
        r.setdefault("days", None)
        r.setdefault("inst", "")
        r.setdefault("flag", "")
        r.setdefault("flows", [])

        ac_low = str(r.get("asset_class") or "").lower()
        is_mf = "pms" not in ac_low and "equity" not in ac_low or "mutual" in ac_low or r.get("AssetClass") == "Mutual Fund"
        if r.get("asset_class") in ("Direct Equity", "PMS"):
            is_mf = False

        if is_mf and re.search(r"\bIDCW\b|\bpayout\b|\breinvest", str(r.get("name") or ""), re.I):
            msg = f"{r.get('name')}: IDCW plan, but the AMFI price history available is the Growth plan's, so its year-end values and index comparison use Growth NAV and differ from the true IDCW values."
            if msg not in data.setdefault("warnings", []):
                data["warnings"].append(msg)
        if is_mf and lookups[0]:
            matched, m_type, m_warn = pr_api._match_scheme(
                r.get("name") or "", r.get("isin"), r.get("code"), lookups, idx
            )
            # the scheme a row is matched to decides its whole NAV history, so an ambiguous or failed match must be said out
            # loud: it was being discarded here, and a wrong match prints another fund's 31 Mar values with no mark
            if m_warn:
                data.setdefault("warnings", []).append(m_warn)
            if matched:
                if not r.get("code") and matched.get("code"):
                    r["code"] = str(matched["code"])
                if not r.get("category") and matched.get("cat_label"):
                    r["category"] = str(matched["cat_label"])
                if m_type == "matched_name" and matched.get("plan") and portfolio_screen.detect_plan(r.get("name") or "") == "Unknown":
                    data.setdefault("warnings", []).append(
                        f"{r.get('name')} ({r.get('folio')}): the statement does not say Direct or Regular, so it is valued on the "
                        f"{matched['plan']} plan's NAV history ({matched.get('code')}); a Direct holding would show a higher return.")
        if not r.get("category"):
            r["category"] = (
                "PMS Strategy" if r.get("asset_class") == "PMS"
                else "Direct Equity" if r.get("asset_class") == "Direct Equity"
                else cas.infer_scheme_category(r.get("name") or "").removesuffix(" Fund")
            )

        inv = float(r.get("invested") or 0.0)
        val = float(r.get("value") or 0.0)
        r["abs_ret"] = round(((val + float(r.get("div_payout") or 0)) / inv - 1) * 100, 2) if inv > 0 else 0.0  # withdrawals are money returned

        # A PMS line that only states a start date and a contribution (no withdrawals) is one dated contribution: that makes its
        # XIRR and year-by-year cells computable. The assumption is stated in the report warnings.
        f0 = _iso_date(r.get("from_date"))
        if r["asset_class"] == "PMS" and not r.get("flows") and f0 and inv > 0 and not float(r.get("div_payout") or 0) and f0 < val_iso:
            r["flows"] = [[f0, inv]]
            msg = f"{r['name']}: the statement gives one start date and no withdrawals, so its XIRR assumes a single contribution on {f0}."
            if msg not in data.setdefault("warnings", []):
                data["warnings"].append(msg)

        # Resolve per-row cash flows and XIRR / implied timeframe
        raw_fl = [( _iso_date(str(d)) or str(d), float(a) ) for d, a in (r.get("flows") or []) if d and a]
        raw_fl = [(d, a) for d, a in raw_fl if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d)]
        ok_fl = [(d, a) for d, a in raw_fl if _real_date(d) and d <= val_iso]  # impossible or post-valuation dates cannot be cash flows
        if len(ok_fl) < len(raw_fl) or len(ok_fl) < len([1 for _d, _a in (r.get("flows") or []) if _d and _a]):
            data.setdefault("warnings", []).append(f"{r.get('name')} ({r.get('folio')}): {len(r.get('flows') or []) - len(ok_fl)} cash flow(s) with an invalid or post-valuation date were ignored.")
            r["flows"] = [[d, a] for d, a in ok_fl]
        raw_fl = ok_fl
        rend = min(_iso_date(r.get("nav_date")) or val_iso, val_iso)  # the value is struck on its own NAV date (e.g. 27 Nov), not the report date
        if r["asset_class"] != "PMS":
            dated_rows, no_flow_rows = dated_rows + bool(raw_fl), no_flow_rows + (not raw_fl and not r.get("inst"))  # a stated instalment count is a schedule, not a gap (from_date is not a marker: enrichment fills it in)
        if raw_fl:
            dates_only = sorted(d for d, _ in raw_fl)
            if not r.get("from_date"):
                r["from_date"] = dates_only[0]
            if not r.get("to_date") and len(dates_only) > 1:
                r["to_date"] = dates_only[-1]
            if not r.get("inst"):
                r["inst"] = str(sum(1 for _, a in raw_fl if a > 0))
            span_d = max((date.fromisoformat(rend) - date.fromisoformat(dates_only[0])).days, 1)
            r["days"] = r.get("days") or span_d
            if span_d < 365 and not r.get("flag"):
                r["flag"] = "†"
            if not r.get("ann_ret"):
                if span_d >= 365 and val > 0:
                    cf_xirr = [(d, -a) for d, a in raw_fl if d < rend]
                    if cf_xirr:
                        res_x = calculate_xirr(cf_xirr, terminal_value=val, terminal_date=rend)
                        if res_x.get("xirr") is not None:
                            r["ann_ret"] = round(res_x["xirr"] * 100, 2)
                if not r.get("ann_ret"):
                    r["ann_ret"] = r["abs_ret"]
            elif span_d >= 365 and val > 0 and r.get("asset_class") != "PMS":  # provider XIRR must agree with its own dated purchases
                res_c = calculate_xirr([(d, -a) for d, a in raw_fl if d < rend], terminal_value=val, terminal_date=rend)
                if res_c.get("xirr") is not None and abs(res_c["xirr"] * 100 - r["ann_ret"]) > 1.0:
                    data.setdefault("warnings", []).append(f"{r.get('name')} ({r.get('folio')}): provider XIRR {r['ann_ret']:.2f}% differs from {res_c['xirr'] * 100:.2f}% recomputed from its dated purchases; check the statement.")
            # shortcut: PMS contribution dates are unknown; for the portfolio XIRR use the single day-one amount that reproduces the
            # provider's own IRR (a lump of the full contribution understates it). Upgrade when a dated PMS ledger is uploaded.
            pms_eq = r.get("asset_class") == "PMS" and span_d >= 365 and val > 0 and float(r.get("ann_ret") or 0) > -99
            for d, a in raw_fl:
                if pms_eq and d == dates_only[0]:
                    a = val / (1 + float(r["ann_ret"]) / 100) ** (span_d / 365.25)
                all_dated_flows.append((d, -a))
                if earliest_date is None or d < earliest_date:
                    earliest_date = d
            if val > 0:
                all_dated_flows.append((rend, val))
        else:
            # Derive timeframe & synthetic flow from from_date, days, or XIRR / NAV history
            f_iso = _iso_date(r.get("from_date"))
            if not f_iso and r.get("days") and int(r["days"]) > 0:
                f_iso = (val_d - timedelta(days=int(r["days"]))).isoformat()
                r["from_date"] = f_iso
            ann = float(r.get("ann_ret") or 0.0)
            abs_r = float(r.get("abs_ret") or 0.0)
            if not f_iso and inv > 0 and val > 0:
                if abs(ann - abs_r) <= 0.06 and abs(abs_r) > 0.1 and r.get("code"):
                    imp_d = pr_api._solve_implied_date(str(r["code"]), val_d, inv, val)
                    if imp_d:
                        f_iso = imp_d.isoformat()
                        r["from_date"] = f_iso
                        r["days"] = (val_d - imp_d).days
                        r["flag"] = "†"
                elif ann and 1 + ann / 100 > 0.1 and val / inv > 0 and abs(ann) > 0.05:
                    try:
                        yrs = math.log(val / inv) / math.log(1 + ann / 100)
                    except (ValueError, ZeroDivisionError):
                        yrs = 0.0
                    if 0.1 <= yrs <= 35:
                        span_days = max(30, round(yrs * 365.25))
                        imp_d = val_d - timedelta(days=span_days)
                        f_iso = imp_d.isoformat()
                        r["from_date"] = f_iso
                        r["days"] = span_days
                        r["flag"] = r.get("flag") or ("†" if yrs < 1.0 else "*")
                elif r.get("code"):
                    imp_d = pr_api._solve_implied_date(str(r["code"]), val_d, inv, val)
                    if imp_d:
                        f_iso = imp_d.isoformat()
                        r["from_date"] = f_iso
                        r["days"] = (val_d - imp_d).days
                        r["flag"] = r.get("flag") or ("†" if r["days"] < 365 else "*")
            if f_iso:
                try:
                    fd_obj = date.fromisoformat(f_iso[:10])
                    span_d = max((val_d - fd_obj).days, 1)
                    r["days"] = r.get("days") or span_d
                    if not r.get("ann_ret") and inv > 0 and val > 0:
                        if span_d >= 365:
                            cagr_v = (math.pow(val / inv, 365.25 / span_d) - 1.0) * 100
                            r["ann_ret"] = round(cagr_v, 2)
                        else:
                            r["ann_ret"] = r["abs_ret"]
                            r["flag"] = r.get("flag") or "†"
                    if inv > 0 and val > 0 and fd_obj < val_d:
                        # shortcut: PMS contribution dates are unknown, so use the single day-one amount that reproduces the provider's own IRR
                        # (a lump of the full contribution understates the portfolio XIRR); upgrade when a dated PMS ledger is uploaded
                        eq = val / (1 + ann / 100) ** (span_d / 365.25) if r.get("asset_class") == "PMS" and span_d >= 365 and ann > -99 else inv
                        all_dated_flows.append((fd_obj.isoformat(), -eq))
                        all_dated_flows.append((val_iso, val))
                        if earliest_date is None or fd_obj.isoformat() < earliest_date:
                            earliest_date = fd_obj.isoformat()
                except ValueError:
                    pass

        r["ann_ret"] = max(-100.0, min(1e5, float(r.get("ann_ret") or 0.0)))  # the API rejects anything outside this range
        r["period"] = _period_label(r.get("from_date") or "", r.get("to_date") or "", r.get("days"), str(r.get("inst") or ""))

        if is_mf and (inv > 0 or val > 0):
            f_ym = (r.get("from_date") or "")[:7] if re.match(r"^\d{4}-\d{2}", str(r.get("from_date") or "")) else ""
            t_ym = (r.get("to_date") or "")[:7] if re.match(r"^\d{4}-\d{2}", str(r.get("to_date") or "")) else ""
            mf_holdings.append({
                "code": str(r.get("code") or f"{990000 + idx}"),
                "name": re.sub(r" - (Regular|Direct) Plan.*$", "", str(r.get("name") or "")),
                "typ": str(r.get("category") or ""),
                "invested": inv,
                "value": val,
                "from": f_ym,
                "to": t_ym,
                "period": r["period"],
                "inst": str(r.get("inst") or ""),
                "ret": float(r["ann_ret"]) if r.get("ann_ret") else None,
                "flag": r.get("flag") if r.get("flag") in ("†", "*") else "",
                "flows": [[d, a] for d, a in raw_fl],
            })

    # Calculate overall portfolio XIRR if not already printed or if computable from flows
    if data.get("xirr") is None and dated_rows and no_flow_rows:
        # real and modelled flows are mixed: still give the XIRR (a pooled money-weighted figure) but say plainly that it is approximate
        msg = (f"Portfolio XIRR is approximate: {no_flow_rows} of {dated_rows + no_flow_rows} holdings have no dated transactions, so each is modelled as one purchase "
               "on the date implied by its provider XIRR. Upload their transaction-wise statements for the exact figure.")
        if msg not in data.setdefault("warnings", []):
            data["warnings"].append(msg)
    if data.get("xirr") is None and len(all_dated_flows) >= 2:
        rx = calculate_xirr(all_dated_flows)
        if rx.get("xirr") is not None:
            data["xirr"] = round(rx["xirr"] * 100, 2)
    if data.get("xirr") is None:
        weighted = [(float(r.get("value") or 0.0), float(r.get("ann_ret") or 0.0)) for r in rows if (r.get("value") or 0) > 0 and r.get("ann_ret")]
        tot_w = sum(w for w, _ in weighted)
        if tot_w > 0:
            data["xirr"] = round(sum(w * x for w, x in weighted) / tot_w, 2)

    # Aggregate MF holdings by code for benchmark comparison & FH live analysis
    by_code: dict[str, dict[str, Any]] = {}
    for mh in mf_holdings:
        c = mh["code"]
        if c not in by_code:
            by_code[c] = dict(mh, flows=list(mh["flows"]), _rw=(mh["ret"] or 0.0) * mh["value"])
        else:
            cur = by_code[c]
            cur["invested"] = round(cur["invested"] + mh["invested"], 2)
            cur["value"] = round(cur["value"] + mh["value"], 2)
            cur["flows"].extend(mh["flows"])
            if mh["from"] and (not cur["from"] or mh["from"] < cur["from"]):
                cur["from"] = mh["from"]
            if mh["to"] and (not cur["to"] or mh["to"] > cur["to"]):
                cur["to"] = mh["to"]
            if mh["ret"] is not None:
                cur["_rw"] += mh["ret"] * mh["value"]
                if cur["value"] > 0:
                    cur["ret"] = round(cur["_rw"] / cur["value"], 2)
    agg_mf = list(by_code.values())
    for mh in agg_mf:
        mh.pop("_rw", None)

    cmp_data, fh_analysis = (None, None)
    if agg_mf:
        try:
            cmp_data, fh_analysis = pr_api.build_analysis(agg_mf, val_iso, portfolio_xirr=data.get("xirr"))
        except Exception:
            cmp_data, fh_analysis = (None, None)

    # Asset Allocation & Category Allocation Matrices across ALL rows (MF + PMS + Direct Equity)
    tot_val = sum(float(r.get("value") or 0.0) for r in rows)
    asset_map: dict[str, dict[str, Any]] = {}
    cat_map: dict[str, dict[str, Any]] = {}
    for r in rows:
        ac = str(r.get("asset_class") or "Mutual Fund")
        cat = str(r.get("category") or "Other")
        inv = float(r.get("invested") or 0.0)
        val = float(r.get("value") or 0.0)
        for m_dict, key in ((asset_map, ac), (cat_map, cat)):
            entry = m_dict.setdefault(key, {"name": key, "count": 0, "invested": 0.0, "value": 0.0, "gain": 0.0, "weight": 0.0, "abs_ret": 0.0})
            entry["count"] += 1
            entry["invested"] = round(entry["invested"] + inv, 2)
            entry["value"] = round(entry["value"] + val, 2)
            entry["wd"] = entry.get("wd", 0.0) + float(r.get("div_payout") or 0.0)
    for m_dict in (asset_map, cat_map):
        for entry in m_dict.values():
            wd = entry.pop("wd", 0.0)  # withdrawals are money returned
            entry["gain"] = round(entry["value"] + wd - entry["invested"], 2)
            entry["weight"] = round(entry["value"] / tot_val * 100, 2) if tot_val > 0 else 0.0
            entry["abs_ret"] = round(((entry["value"] + wd) / entry["invested"] - 1) * 100, 2) if entry["invested"] > 0 else 0.0

    asset_allocation = sorted(asset_map.values(), key=lambda x: -x["value"])
    category_allocation = sorted(cat_map.values(), key=lambda x: -x["value"])

    # Attach live FH score/signal back onto each row
    live_lookup = (fh_analysis or {}).get("live") or {}
    per_fund_cmp = (cmp_data or {}).get("per_fund") or {}
    for r in rows:
        c = str(r.get("code") or "")
        lv = live_lookup.get(c) or {}
        pf = per_fund_cmp.get(c) or {}
        r["fh_score"] = lv.get("fh_score")
        r["fh_signal"] = lv.get("fh_signal")
        r["fh_recommended"] = bool(lv.get("recommended"))
        r["lead_n500_pct"] = pf.get("pct")
        r["lead_n500_inr"] = pf.get("inr")

    # Build risk & capture matrix for funds with live data
    risk_matrix = []
    seen_codes: set[str] = set()
    for r in rows:
        c = str(r.get("code") or "")
        if not c or c in seen_codes or c not in live_lookup:
            continue
        seen_codes.add(c)
        lv = live_lookup[c]
        risk_matrix.append({
            "code": c,
            "name": re.sub(r" - (Regular|Direct) Plan.*$", "", str(r.get("name") or lv.get("name") or c)),
            "category": str(r.get("category") or lv.get("cat_label") or ""),
            "value": round(sum(float(x.get("value") or 0.0) for x in rows if str(x.get("code") or "") == c), 2),
            "cagr_3y": lv.get("cagr_3y"),
            "cap_up_3y": lv.get("cap_up_3y"),
            "cap_down_3y": lv.get("cap_down_3y"),
            "cap_ratio_3y": lv.get("cap_ratio_3y"),
            "max_dd_3y": lv.get("max_dd_3y"),
            "max_dd_all": lv.get("max_dd_all"),
            "history_years": lv.get("history_years"),
            "fh_score": lv.get("fh_score"),
            "fh_signal": lv.get("fh_signal"),
            "recommended": bool(lv.get("recommended")),
            "nav_date": lv.get("nav_date"),
            "reason": lv.get("reason") or "",
        })

    inc_iso = _iso_date(client.get("inception"))
    if earliest_date and (not inc_iso or earliest_date < inc_iso):
        client["inception"] = _fmt_date(earliest_date)
    elif inc_iso and not earliest_date:
        earliest_date = inc_iso
    timeframe_days = (val_d - date.fromisoformat(earliest_date)).days if earliest_date and re.fullmatch(r"\d{4}-\d{2}-\d{2}", earliest_date) else None
    timeframe_str = ""
    if earliest_date:
        yrs_s = f"{_dur(date.fromisoformat(earliest_date), val_d)} ({timeframe_days:,} days)" if timeframe_days else ""
        timeframe_str = f"{_fmt_date(earliest_date)} to {_fmt_date(latest_date)}" + (f" · {yrs_s}" if yrs_s else "")
    elif client.get("inception"):
        timeframe_str = f"{client['inception']} to {client.get('date') or _fmt_date(latest_date)}"
    client["timeframe"] = client.get("timeframe") or timeframe_str

    # ValueMetrics-style Category Flow & Valuation Matrix (Grouped by Equity, Hybrid/Debt/Commodity, PMS, Direct Equity)
    tot_inv_all = round(sum(float(r.get("invested") or 0.0) for r in rows), 2)
    tot_val_all = round(sum(float(r.get("value") or 0.0) for r in rows), 2)
    tot_gain_all = round(tot_val_all - tot_inv_all, 2)
    grp_order = ("Equity Schemes", "Hybrid, Debt & Commodity Schemes", "PMS Strategies", "Direct Equity")
    grp_buckets: dict[str, dict[str, dict[str, Any]]] = {g: {} for g in grp_order}
    for r in rows:
        grp = _classify_asset_group(str(r.get("asset_class") or ""), str(r.get("category") or ""))
        cat_name = str(r.get("category") or r.get("asset_class") or "Other")
        g_dict = grp_buckets.setdefault(grp, {})
        c_rec = g_dict.setdefault(cat_name, {"category": cat_name, "gross_invested": 0.0, "net_gain": 0.0, "current_value": 0.0, "schemes_count": 0})
        inv_v = float(r.get("invested") or 0.0)
        val_v = float(r.get("value") or 0.0)
        c_rec["gross_invested"] = round(c_rec["gross_invested"] + inv_v, 2)
        c_rec["current_value"] = round(c_rec["current_value"] + val_v, 2)
        c_rec["net_gain"] = round(c_rec["current_value"] - c_rec["gross_invested"], 2)
        c_rec["schemes_count"] += 1

    cat_flow_groups: list[dict[str, Any]] = []
    for grp in grp_order:
        c_map = grp_buckets.get(grp) or {}
        if not c_map:
            continue
        g_inv = round(sum(x["gross_invested"] for x in c_map.values()), 2)
        g_val = round(sum(x["current_value"] for x in c_map.values()), 2)
        g_gain = round(g_val - g_inv, 2)
        g_cnt = sum(x["schemes_count"] for x in c_map.values())
        g_rows = []
        for sr_i, item in enumerate(sorted(c_map.values(), key=lambda x: -x["current_value"]), 1):
            cnt = max(item["schemes_count"], 1)
            g_rows.append({
                "sr": sr_i,
                "category": item["category"],
                "gross_invested": item["gross_invested"],
                "gross_share_pct": round(item["gross_invested"] / g_inv * 100, 1) if g_inv > 0 else 0.0,
                "net_gain": item["net_gain"],
                "net_gain_share_pct": round(item["net_gain"] / g_gain * 100, 1) if abs(g_gain) > 1.0 else 0.0,
                "current_value": item["current_value"],
                "value_share_pct": round(item["current_value"] / g_val * 100, 1) if g_val > 0 else 0.0,
                "portfolio_share_pct": round(item["current_value"] / tot_val_all * 100, 1) if tot_val_all > 0 else 0.0,
                "schemes_count": item["schemes_count"],
                "avg_value": round(item["current_value"] / cnt, 2),
                "abs_ret": round((item["current_value"] / item["gross_invested"] - 1) * 100, 2) if item["gross_invested"] > 0 else 0.0,
            })
        cat_flow_groups.append({
            "group": grp,
            "total_label": f"Total {grp}",
            "rows": g_rows,
            "subtotal": {
                "gross_invested": g_inv,
                "net_gain": g_gain,
                "current_value": g_val,
                "schemes_count": g_cnt,
                "avg_value": round(g_val / max(g_cnt, 1), 2),
                "abs_ret": round((g_val / g_inv - 1) * 100, 2) if g_inv > 0 else 0.0,
            },
        })
    category_flow_matrix = {
        "as_on": client.get("date") or _fmt_date(latest_date),
        "groups": cat_flow_groups,
        "grand_total": {
            "label": "Total Portfolio Holdings",
            "gross_invested": tot_inv_all,
            "net_gain": tot_gain_all,
            "current_value": tot_val_all,
            "schemes_count": len(rows),
            "avg_value": round(tot_val_all / max(len(rows), 1), 2),
            "abs_ret": round((tot_val_all / tot_inv_all - 1) * 100, 2) if tot_inv_all > 0 else 0.0,
        },
    }

    # Monthly / Period Investment & Cash-Flow Trend (Image 2 & Image 3 layouts)
    month_events: dict[str, dict[str, Any]] = {}
    cat_month_events: dict[str, dict[str, float]] = {}
    for r in rows:
        cat_name = str(r.get("category") or r.get("asset_class") or "Other")
        fl_list = r.get("flows") or []
        if fl_list:
            for d_str, amt in fl_list:
                d_iso = _iso_date(str(d_str)) or str(d_str)
                ym = d_iso[:7] if re.match(r"^\d{4}-\d{2}", d_iso) else ""
                if not ym:
                    continue
                rec = month_events.setdefault(ym, {"in_cnt": 0, "out_cnt": 0, "in_amt": 0.0, "out_amt": 0.0})
                fv = float(amt or 0.0)
                if fv >= 0:
                    rec["in_cnt"] += 1
                    rec["in_amt"] = round(rec["in_amt"] + fv, 2)
                    cm = cat_month_events.setdefault(cat_name, {})
                    cm[ym] = round(cm.get(ym, 0.0) + fv, 2)
                else:
                    rec["out_cnt"] += 1
                    rec["out_amt"] = round(rec["out_amt"] + abs(fv), 2)
        else:
            f_iso = _iso_date(r.get("from_date")) or str(r.get("from_date") or "")
            ym = f_iso[:7] if re.match(r"^\d{4}-\d{2}", f_iso) else val_iso[:7]
            inv_v = float(r.get("invested") or 0.0)
            if ym and inv_v > 0:
                rec = month_events.setdefault(ym, {"in_cnt": 0, "out_cnt": 0, "in_amt": 0.0, "out_amt": 0.0})
                inst_n = int(r["inst"]) if str(r.get("inst") or "").isdigit() and int(r["inst"]) > 0 else 1
                rec["in_cnt"] += inst_n
                rec["in_amt"] = round(rec["in_amt"] + inv_v, 2)
                cm = cat_month_events.setdefault(cat_name, {})
                cm[ym] = round(cm.get(ym, 0.0) + inv_v, 2)

    sorted_yms = sorted(month_events.keys())
    monthly_trend: list[dict[str, Any]] = []
    cum_inv = 0.0
    for ym in sorted_yms:
        ev = month_events[ym]
        prev_cum = cum_inv
        net_amt = round(ev["in_amt"] - ev["out_amt"], 2)
        cum_inv = round(max(0.0, cum_inv + net_amt), 2)
        active_h = sum(1 for r in rows if ((_iso_date(r.get("from_date")) or val_iso)[:7] <= ym))
        denom = max(prev_cum, tot_inv_all, 1.0)
        monthly_trend.append({
            "ym": ym,
            "month": _ym_short(ym),
            "active_holdings": max(active_h, 1),
            "inflow_count": ev["in_cnt"],
            "outflow_count": ev["out_cnt"],
            "net_count": ev["in_cnt"] - ev["out_cnt"],
            "gross_inflow": ev["in_amt"],
            "outflow": ev["out_amt"],
            "net_inflow": net_amt,
            "cum_invested": cum_inv,
            "inflow_pct": round(ev["in_amt"] / denom * 100, 1),
            "outflow_pct": round(ev["out_amt"] / denom * 100, 1),
            "net_addition_pct": round(net_amt / denom * 100, 1),
        })
    monthly_trend = monthly_trend[-18:]  # latest 18 periods for clean display

    # Category x Month Inflow Heatmap Matrix (Image 3 layout: trailing up to 12 active months)
    hm_yms = sorted_yms[-12:]
    hm_labels = [_ym_short(y) for y in hm_yms]
    hm_rows = []
    for sr_i, c_entry in enumerate(category_allocation, 1):
        cname = c_entry["name"]
        cm = cat_month_events.get(cname) or {}
        vals_by_m = {_ym_short(y): round(cm.get(y, 0.0), 2) for y in hm_yms}
        row_tot = round(sum(vals_by_m.values()), 2) or c_entry["invested"]
        hm_rows.append({
            "sr": sr_i,
            "category": cname,
            "cells": vals_by_m,
            "total": row_tot,
        })
    hm_col_totals = {_ym_short(y): round(sum((cat_month_events.get(c["name"]) or {}).get(y, 0.0) for c in category_allocation), 2) for y in hm_yms}
    category_monthly_heatmap = {
        "months": hm_labels,
        "rows": hm_rows,
        "column_totals": hm_col_totals,
        "grand_total": round(sum(hm_col_totals.values()), 2) or tot_inv_all,
    }

    data["matrices"] = {
        "timeframe": {
            "inception_date": client.get("inception") or (_fmt_date(earliest_date) if earliest_date else ""),
            "valuation_date": client.get("date") or _fmt_date(latest_date),
            "generated_at": datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y, %H:%M IST"),
            "span_days": timeframe_days,
            "span_short": _dur(date.fromisoformat(earliest_date), val_d, True) if timeframe_days else "",
            "summary": client.get("timeframe") or "",
            "live_nav_date": (fh_analysis or {}).get("nav_date"),
        },
        "asset_allocation": asset_allocation,
        "category_allocation": category_allocation,
        "category_flow_matrix": category_flow_matrix,
        "monthly_trend": monthly_trend,
        "category_monthly_heatmap": category_monthly_heatmap,
        "compare": cmp_data,
        "risk_matrix": risk_matrix,
        "signals": (fh_analysis or {}).get("signals") or {},
        "recommendations": (fh_analysis or {}).get("recommendations") or [],
        "stress_test": (fh_analysis or {}).get("stress_test") or [],
    }
    data["matrices"]["charts"] = build_report_charts(data)
    try:
        from app.report.fy_matrix import fy_matrix

        data["matrices"]["fy"] = fy_matrix(data, pr_api._nav)
    except Exception as e:
        data["matrices"]["fy"] = None
        w = f"Financial-year summary not computed ({type(e).__name__}: {e}); the FY section is omitted."
        if w not in data.setdefault("warnings", []):
            data["warnings"].append(w)
    return data


def _extract_universal_file(name: str, data: bytes, password: str = "", from_bundle: bool = False) -> dict[str, Any]:
    """One unified scraping pipeline for ANY statement file:
    1) Valuation / Folio-wise / Transaction-wise / ProAffluence MF Summary
    2) ProAffluence MF Transaction Report
    3) CAMS / KFintech / NSDL / CDSL Consolidated Account Statement (CAS)
    4) Direct Equity statement
    5) PMS Portfolio Summary & Factsheet
    6) FundsIndia Web Printout / Cards or OCR Boxes
    7) Spreadsheet / CSV / Word / HTML / Generic PDF Table / Universal Text & OCR fallback
    """
    from app.api import portfolio_review as pr_api
    from app.backoffice import portfolio_screen
    from app.backoffice.valuation import ingestion as ing
    from app.backoffice.valuation import layouts
    from app.report import statements

    res: dict[str, Any] = {
        "client": {"name": "", "date": "", "arn": ARN.replace("ARN ", ""), "phone": "", "email": "", "pan": "", "inception": ""},
        "xirr": None,
        "rows": [],
        "factsheets": [],
        "warnings": [],
        "kind": "unrecognised",
        "method": "ocr" if is_image(name, data) else "text",
    }

    if not from_bundle:  # the provider's FY dashboard (SUMMARY / XIRR / Asset Allocation Movement): history for PMS, stock and whole portfolio
        try:
            dtxt = "\n".join(ing.read_pdf_pages(data, password, "plain")) if is_pdf(name, data) else extract_text(name, data)
        except Exception:
            dtxt = ""
        dash = layouts.dashboard([dtxt]) if "Asset Allocation Movement" in dtxt else {}
        if dash.get("table"):
            res.update({"kind": "fy_dashboard", "dashboard": dash})
            hdr = dash.get("header") or {}
            res["client"].update({"name": hdr.get("group_head") or "", "inception": _fmt_date(dash.get("from")), "date": _fmt_date(dash.get("to"))})
            return res

    # A. Non-PDF spreadsheets (XLSX, XLS, CSV, TSV)
    if not is_pdf(name, data) and not is_image(name, data):
        sheet_list = portfolio_screen.read_table_rows(name, data)
        if sheet_list:
            s_rows: list[dict[str, Any]] = []
            all_flows: list[ing.FlowRec] = []
            c_name, st_date, warns = "", "", []
            for idx, t_rows in enumerate(sheet_list):
                h_list, cn, sd = pr_api._extract_table_rows(t_rows)
                if not h_list:
                    l_h, l_sd = portfolio_screen.extract_from_layout_text(
                        "\n".join("   ".join(str(c) for c in r if c is not None and str(c).strip()) for r in t_rows)
                    )
                    h_list = [{
                        "raw_name": x["raw_name"], "isin": x.get("isin"), "amfi_code": x.get("amfi_code"),
                        "folio": x.get("folio"), "units": x.get("units"), "nav": x.get("statement_nav"),
                        "invested": None, "value": x.get("statement_value") or 0.0,
                        "from": "", "to": "", "inst": "", "ret": None, "flag": "", "flows": [],
                    } for x in l_h]
                    sd = sd or (ing.parse_date(l_sd) if l_sd else "")
                c_name = c_name or cn
                st_date = st_date or sd
                fl, fw = ing.flows_from_rows(t_rows, f"sheet{idx + 1}")
                all_flows.extend(fl)
                warns.extend(fw)
                for h in h_list:
                    inv = float(h.get("invested") or 0.0)
                    val = float(h.get("value") or 0.0)
                    s_rows.append(_make_row(
                        name=h.get("raw_name") or h.get("amfi_code") or "Scheme",
                        folio=h.get("folio") or "-",
                        invested=inv,
                        units=float(h.get("units") or 0.0),
                        nav=float(h.get("nav") or 0.0),
                        value=val,
                        ann_ret=float(h["ret"]) if h.get("ret") is not None else 0.0,
                        isin=h.get("isin"),
                        code=h.get("amfi_code"),
                        from_date=h.get("from") or "",
                        to_date=h.get("to") or "",
                        inst=str(h.get("inst") or ""),
                        flag=str(h.get("flag") or ""),
                        flows=h.get("flows") or [],
                    ))
            if s_rows:
                if all_flows and len(s_rows) == 1 and not s_rows[0]["flows"]:
                    s_rows[0]["flows"] = [[f.flow_date, round(f.amount if f.kind in ("deposit", "transfer_in") else -f.amount, 2)]
                                          for f in all_flows if f.flow_date and f.amount]
                res["client"]["name"] = c_name
                res["client"]["date"] = _fmt_date(st_date)
                res["rows"] = s_rows
                res["warnings"] = warns
                res["kind"] = "spreadsheet"
                return res

    # B. PDF-specific structural & encrypted checks
    pages_layout: list[str] = []
    pages_plain: list[str] = []
    pages_pdfium: list[str] = []
    if is_pdf(name, data):
        try:
            text_direct = extract_text(name, data)
        except Exception:
            text_direct = ""
        try:
            pages_layout = ing.read_pdf_pages(data, password, "layout")
            pages_plain = ing.read_pdf_pages(data, password, "plain")
        except ing.ExtractionError as e:
            if e.code == "password_required":
                raise PermissionError(f"{name}: PDF is password-protected; enter the password and click Unlock & parse.") from e
            if not text_direct:
                raise ValueError(f"{name}: {e.args[0]}") from e
        if pages_layout:
            pages_pdfium = ing.pdfium_pages(data, password)
            text = "\n".join(pages_layout)
            if len("".join(pages_layout).strip()) < 80:
                if pages_plain and not ing.is_scanned(pages_plain):  # real text layer that only the layout extractor misses: never OCR it
                    text = text_direct or "\n".join(pages_plain)
                else:
                    res["method"] = "ocr"
                    text = text_direct or "\n".join("\n".join(ls) for ls in map(_ocr_lines, render_pages(data)))
        else:
            text = text_direct
    else:
        text = extract_text(name, data)

    full_plain = "\n".join(pages_plain) if pages_plain else text
    full_pdfium = "\n".join(pages_pdfium) if pages_pdfium else text

    # 0. Prudent CAS 'Client Wise Valuation Report' (text PDF: never needs OCR)
    if cw := parse_client_wise(full_plain):
        res["client"].update({k: (_fmt_date(v) if k == "date" else v) for k, v in cw["client"].items() if v})
        res["xirr"], res["rows"], res["kind"], res["method"] = cw["xirr"], cw["rows"], "client_wise", "text"
        if (heads := full_plain.count(" # ISIN:")) > len(cw["rows"]):
            res["warnings"].append(f"{name}: {heads} scheme headers found but {len(cw['rows'])} read; check the statement before sending the report.")
        if cw["reported_invested"] is not None and cw["reported_value"] is not None:
            res["reported_invested"], res["reported_value"] = cw["reported_invested"], cw["reported_value"]
        return res

    # 1. Folio-wise / Transaction-wise / ProAffluence MF Summary via parse_statement + layouts.folio_wise_mf
    st = parse_statement(text) or (parse_statement(full_plain) if full_plain != text else None)
    fw_h, fw_tot, _fw_w, _ = layouts.folio_wise_mf(pages_plain) if pages_plain else ([], {}, [], [])
    if fw_h and (not st or len(fw_h) > len(st.get("rows") or [])):
        c_info = (st or {}).get("client") or {"name": "", "date": layouts.folio_date(pages_plain) or "", "arn": ARN.replace("ARN ", ""), "phone": ""}
        res["client"].update({k: v for k, v in c_info.items() if v})
        if res["client"]["date"]:
            res["client"]["date"] = _fmt_date(res["client"]["date"])
        res["xirr"] = fw_tot.get("reported_xirr") or (st or {}).get("xirr")
        res["rows"] = [_make_row(
            name=h.security_name, folio=h.account_no or "-", invested=float(h.invested_amount or 0.0),
            units=float(h.quantity or 0.0), nav=float(h.price or 0.0), value=float(h.market_value or 0.0),
            ann_ret=float(h.reported_xirr or 0.0), source_file=name,
        ) for h in fw_h]
        res["kind"] = "folio_wise"
        return res
    if st and st.get("rows"):
        c_info = st["client"]
        # Also check ProAffluence client contact info (PAN, email, mobile)
        pa_c = statements.parse_proaffluence(text)
        if pa_c:
            c_info["name"] = c_info.get("name") or pa_c["client"].get("name") or ""
            c_info["phone"] = c_info.get("phone") or pa_c["client"].get("mobile") or ""
            c_info["email"] = pa_c["client"].get("email") or ""
            c_info["pan"] = pa_c["client"].get("pan") or ""
        res["client"].update({k: v for k, v in c_info.items() if v})
        if res["client"]["date"]:
            res["client"]["date"] = _fmt_date(res["client"]["date"])
        res["xirr"] = st.get("xirr")
        res["reported_invested"], res["reported_value"] = st.get("reported_invested"), st.get("reported_value")
        res["rows"] = [_make_row(
            name=r["name"], folio=r["folio"], invested=r["invested"], investments=r.get("investments"),
            div_reinv=r.get("div_reinv", 0.0), div_payout=r.get("div_payout", 0.0),
            units=r.get("units", 0.0), nav=r.get("nav", 0.0), value=r["value"], ann_ret=r.get("ann_ret", 0.0),
            from_date=r.get("from_date", ""), to_date=r.get("to_date", ""), days=r.get("days"),
            inst=r.get("inst", ""), flag=r.get("flag", ""), flows=r.get("flows"), source_file=name, lots=r.get("lots"),
        ) for r in st["rows"]]
        res["kind"] = "transaction_wise" if any(r.get("flows") for r in st["rows"]) else ("mf_summary" if "MF Summary Report" in text else "folio_wise")
        return res

    # 2. ProAffluence MF Transaction Report
    txn = pr_api._parse_mf_txn_report(pages_layout or [text]) or (pr_api._parse_mf_txn_report(pages_pdfium) if pages_pdfium else None)
    if txn and txn.get("holdings"):
        res["client"]["name"] = txn.get("client_name") or ""
        res["client"]["date"] = _fmt_date(txn.get("val_date"))
        res["xirr"] = txn.get("portfolio_xirr")
        for h in txn["holdings"]:
            fls = [(d, a) for d, a in (h.get("flows") or []) if d and a]
            pos_dates = sorted(d for d, a in fls if a > 0)
            res["rows"].append(_make_row(
                name=h.get("raw_name") or "Scheme", folio=h.get("folio") or "-",
                invested=float(h.get("invested") or 0.0), units=float(h.get("units") or 0.0),
                nav=float(h.get("nav") or 0.0), value=float(h.get("value") or 0.0),
                isin=h.get("isin"), code=h.get("amfi_code"),
                from_date=pos_dates[0] if pos_dates else "",
                to_date=(pos_dates[0] if len(pos_dates) == 1 else pos_dates[-1]) if pos_dates else "",
                inst=str(len(pos_dates)) if pos_dates else "",
                flows=fls, lots=h.get("lots"), nav_date=h.get("nav_date") or "",
            ))
        res["kind"] = "mf_txn"
        blocks = len(re.findall(r"Avg NAV:", "\n".join(pages_layout or [text])))
        if blocks > len(txn["holdings"]):  # a scheme block the reader could not parse must never vanish silently
            res["warnings"].append(f"{name}: {blocks} scheme blocks found but {len(txn['holdings'])} read; check the statement before sending the report.")
        return res

    # 3. CAMS / KFintech / NSDL / CDSL Consolidated Account Statement (CAS)
    if is_pdf(name, data):
        try:
            cas_res = pr_api._parse_cas_pdf(data, password)
        except Exception as e:
            if "password" in str(e).lower():
                raise PermissionError(f"{name}: incorrect password for this PDF statement.") from e
            cas_res = None
        if cas_res and cas_res.get("holdings"):
            res["client"]["name"] = cas_res.get("client_name") or ""
            res["client"]["date"] = _fmt_date(cas_res.get("val_date"))
            res["xirr"] = cas_res.get("portfolio_xirr")
            for h in cas_res["holdings"]:
                fls = [(d, a) for d, a in (h.get("flows") or []) if d and a]
                pos_dates = sorted(d for d, a in fls if a > 0)
                res["rows"].append(_make_row(
                    name=h.get("raw_name") or "Scheme", folio=h.get("folio") or "-",
                    invested=float(h.get("invested") or 0.0), units=float(h.get("units") or 0.0),
                    nav=float(h.get("nav") or 0.0), value=float(h.get("value") or 0.0),
                    isin=h.get("isin"), code=h.get("amfi_code"),
                    from_date=pos_dates[0] if pos_dates else "",
                    to_date=(pos_dates[0] if len(pos_dates) == 1 else pos_dates[-1]) if pos_dates else "",
                    inst=str(len(pos_dates)) if pos_dates else "",
                    flows=fls,
                ))
            res["kind"] = "cas"
            return res

    # 4. Direct Equity Statement
    dh, _dt, ddate, _ = layouts.direct_equity(pages_plain or [text])
    if dh:
        res["client"]["date"] = _fmt_date(ddate)
        for h in dh:
            res["rows"].append(_make_row(
                name=h.security_name, folio="Direct Equity",
                invested=float(h.invested_amount or 0.0), units=float(h.quantity or 0.0),
                nav=float(h.price or 0.0), value=float(h.market_value or 0.0),
                asset_class="Direct Equity", category="Direct Equity",
            ))
        res["kind"] = "direct_equity"
        return res

    # 5. PMS Statement / Factsheet
    pms_st = statements.parse_pms(text)
    if pms_st:
        p = pms_st["pms"]
        res["client"]["name"] = pms_st["client"].get("name") or ""
        res["client"]["date"] = _fmt_date(pms_st.get("as_on"))
        res["client"]["inception"] = _fmt_date(p.get("inception"))
        res["xirr"] = pms_st["grand_total"].get("xirr")
        as_on = _iso_date(pms_st.get("as_on"))
        row = _make_row(
            name=f"{pms_st['provider']} - {p.get('strategy') or 'PMS'}".strip(" -"),
            folio=p.get("account") or "PMS",
            invested=float(p["contribution"]),  # contribution = invested; the withdrawal is shown apart, never netted off
            investments=float(p["contribution"]),
            div_payout=float(p.get("withdrawal") or 0.0),
            units=1.0,
            nav=float(p["value"]),
            value=float(p["value"]),
            ann_ret=float(pms_st["grand_total"].get("xirr") or 0.0),
            asset_class="PMS",
            category="PMS Strategy",
            from_date=_iso_date(p.get("inception")),
            to_date=as_on,  # portfolio value is dated to the statement's as-on date
            nav_date=as_on,
        )
        row["provider"] = pms_st["provider"]
        if as_on:
            row["fy_values"] = {as_on: float(p["value"])}
        res["rows"].append(row)
        if p.get("withdrawal"):
            res["warnings"].append("PMS statement gives no dates for contributions or withdrawals: its XIRR is the provider's own figure, not recomputed.")
        res["factsheets"].append(statements.pms_factsheet(pms_st))
        res["warnings"].extend(pms_st.get("warnings") or [])
        res["kind"] = "pms"
        return res

    # 6. FundsIndia Web Printout / Cards or OCR Boxes
    if is_pdf(name, data) and (pages_pdfium or pages_layout):
        card_h, card_tot, _, _ = ing.holdings_from_cards(pages_pdfium or pages_layout)
        if card_h:
            if m := ing._PRINT_DATE.search(full_pdfium or text):
                res["client"]["date"] = _fmt_date(ing.parse_date(m.group(1)))
            for h in card_h:
                res["rows"].append(_make_row(
                    name=h.security_name, folio=h.account_no or "FundsIndia",
                    invested=float(h.invested_amount or 0.0), value=float(h.market_value or 0.0),
                ))
            res["kind"] = "cards"
            return res

    if is_image(name, data) or re.search(r"funds[il1]ndia", (text + full_pdfium).lower()):
        try:
            fi_ocr = statements.parse_fundsindia(statements.fundsindia_pages(name, data))
            if fi_ocr and fi_ocr.get("categories"):
                res["client"]["name"] = fi_ocr["client"].get("name") or ""
                res["client"]["date"] = _fmt_date(fi_ocr.get("as_on"))
                res["xirr"] = fi_ocr["grand_total"].get("xirr")
                for c in fi_ocr["categories"]:
                    for f in c.get("funds") or []:
                        res["rows"].append(_make_row(
                            name=f["name"], folio=c.get("name") or "FundsIndia",
                            invested=float(f.get("invested") or 0.0), value=float(f.get("current") or 0.0),
                            ann_ret=float(f.get("ann_ret") or 0.0),
                        ))
                if res["rows"]:
                    res["warnings"].extend(fi_ocr.get("warnings") or [])
                    res["kind"] = "ocr"
                    res["method"] = "ocr"
                    return res
        except Exception:
            pass

    # 7. Generic tabular PDF (header-driven or positional columns)
    if is_pdf(name, data) and pages_layout:
        cands = [ing.holdings_from_text(pages_layout), ing.holdings_from_columns(data, password)]
        best_h, best_tot, best_w, _ = ing.pick_best(cands)
        if best_h:
            _, meta, _ = ing.scan_scalars(text.splitlines())
            res["client"]["date"] = _fmt_date(meta.get("statement_date"))
            res["xirr"] = best_tot.get("reported_xirr")
            for h in best_h:
                if (h.market_value or 0) <= 0 and (h.quantity or 0) <= 0:
                    continue
                res["rows"].append(_make_row(
                    name=h.security_name, folio=h.account_no or meta.get("account_no") or "-",
                    invested=float(h.invested_amount or 0.0), units=float(h.quantity or 0.0),
                    nav=float(h.price or 0.0), value=float(h.market_value or 0.0),
                    ann_ret=float(h.reported_xirr or 0.0), isin=h.isin,
                ))
            if res["rows"]:
                res["warnings"].extend(best_w)
                res["kind"] = "table_pdf"
                return res

    # 8. Universal text / layout fallback (Word, HTML, pasted text, custom broker statements, OCR text)
    t_rows = [[c.strip() for c in re.split(r"[,\t]", ln)] for ln in text.splitlines() if ln.strip()]
    h_paste, cn_p, sd_p = pr_api._extract_table_rows(t_rows)
    if h_paste:
        res["client"]["name"] = cn_p
        res["client"]["date"] = _fmt_date(sd_p)
        for h in h_paste:
            res["rows"].append(_make_row(
                name=h.get("raw_name") or h.get("amfi_code") or "Scheme",
                folio=h.get("folio") or "-",
                invested=float(h.get("invested") or 0.0), units=float(h.get("units") or 0.0),
                nav=float(h.get("nav") or 0.0), value=float(h.get("value") or 0.0),
                ann_ret=float(h["ret"]) if h.get("ret") is not None else 0.0,
                isin=h.get("isin"), code=h.get("amfi_code"),
                from_date=h.get("from") or "", to_date=h.get("to") or "",
                inst=str(h.get("inst") or ""), flag=str(h.get("flag") or ""),
            ))
        res["kind"] = "text"
        return res

    for cand_txt in (text, full_pdfium):
        for ext in (portfolio_screen.extract_from_layout_text, portfolio_screen.extract_universal_from_text):
            eh, esd = ext(cand_txt)
            if eh:
                res["client"]["date"] = _fmt_date(esd)
                for x in eh:
                    res["rows"].append(_make_row(
                        name=x["raw_name"], folio=x.get("folio") or "-",
                        invested=float(x.get("invested_value") or 0.0),
                        units=float(x.get("units") or 0.0), nav=float(x.get("statement_nav") or 0.0),
                        value=float(x.get("statement_value") or 0.0),
                        isin=x.get("isin"), code=x.get("amfi_code"), source_file=name,
                    ))
                res["kind"] = "text"
                return res

    # 8.5. Generic financial / analytical table row fallback (ValueMetrics / custom 2+ column tables without folios or units*NAV)
    gen_rows: list[dict[str, Any]] = []
    skip_re = re.compile(r"(?i)^\s*(?:sr\.?\b|s\.?\s*no|total\b|grand\s+total|sub\s*total|month\b|category\s+name|scheme\s+name|fund\s+name|gross\s+flows|net\s+flows|aum\b|numbers\s+in|note\b|disclaimer|amfi|arn\b|page\s+\d)")
    row_re = re.compile(r"^\s*(?:\d{1,3}\s+)?([A-Za-z][A-Za-z0-9 &/.\-()]{2,65}?)\s+((?:[₹(]?-?\d[\d,]*(?:\.\d+)?%?\)?\s*){2,})$")
    for ln in text.splitlines():
        s_ln = ln.strip()
        if not s_ln or skip_re.match(s_ln):
            continue
        m_row = row_re.match(s_ln)
        if not m_row:
            continue
        lbl = re.sub(r"\s+", " ", m_row.group(1)).strip()
        if len(re.findall(r"[A-Za-z]", lbl)) < 3 or skip_re.match(lbl):
            continue
        toks = re.findall(r"[₹(]?-?\d[\d,]*(?:\.\d+)?%?\)?", m_row.group(2))
        money_nums = [_num(t) for t in toks if not t.endswith("%")]
        pct_nums = [_num(t) for t in toks if t.endswith("%")]
        if len(money_nums) >= 2:
            if len(money_nums) >= 3 and money_nums[2] >= money_nums[0] and abs((money_nums[0] + money_nums[1]) - money_nums[2]) <= max(5.0, 0.25 * money_nums[2]):
                inv_v, val_v = money_nums[0], money_nums[2]
            else:
                inv_v, val_v = money_nums[0], money_nums[1]
            if inv_v > 0 or val_v > 0:
                gen_rows.append(_make_row(
                    name=lbl, folio="-", invested=max(0.0, inv_v), value=max(0.0, val_v),
                    ann_ret=pct_nums[-1] if pct_nums else 0.0, source_file=name,
                ))
    if gen_rows:
        res["rows"] = gen_rows
        res["kind"] = "analytical_table"
        return res

    # 9. Factsheet highlights
    fs = parse_factsheet(name, text)
    if fs:
        res["factsheets"].append(fs)
        res["kind"] = "factsheet"
        return res

    if not from_bundle:
        res["warnings"].append(f"{name}: no fund statement rows or factsheet figures recognised.")
    return res


def parse_files(files: list[tuple[str, bytes]], password: str = "") -> dict[str, Any]:
    from app.backoffice.valuation import bundle

    out: dict[str, Any] = {
        "client": {"name": "", "date": "", "arn": ARN.replace("ARN ", ""), "phone": "", "email": "", "pan": "", "inception": "", "timeframe": ""},
        "xirr": None,
        "rows": [],
        "factsheets": [],
        "warnings": [],
        "file_results": [],
        "source_files": [],
        "attach_statements": True,
        "dashboard": None,
    }
    names_by_file: dict[str, str] = {}
    dates_by_file: dict[str, str] = {}
    expanded: list[tuple[str, bytes, bool, str]] = []
    for name, data in files:
        orig_fid = store_statement_blob(name, data, password)
        if is_pdf(name, data):
            try:
                secs, dash = bundle.split(data, password)
            except Exception:
                secs, dash = [], {}
            if dash and (not out["dashboard"] or (dash.get("table") and not out["dashboard"].get("table"))):
                out["dashboard"] = dash
                if dash.get("from") and not out["client"]["inception"]:
                    out["client"]["inception"] = _fmt_date(dash["from"])
                if dash.get("to") and not out["client"]["date"]:
                    out["client"]["date"] = _fmt_date(dash["to"])
                if dash.get("since_inception_xirr") is not None and out["xirr"] is None:
                    out["xirr"] = float(dash["since_inception_xirr"])
            if secs:
                stem = name.rsplit(".", 1)[0]
                for s in secs:
                    sec_name = f"{stem} - {s['label']}.pdf"
                    sec_fid = store_statement_blob(sec_name, s["data"], "")
                    expanded.append((sec_name, s["data"], True, sec_fid))
                if orig_fid:
                    out["source_files"].append({"id": orig_fid, "name": name, "kind": "bundle", "size": len(data)})
                continue
        expanded.append((name, data, False, orig_fid))

    for name, data, from_bundle, fid in expanded:
        try:
            r = _extract_universal_file(name, data, password=password, from_bundle=from_bundle)
        except PermissionError as pe:
            out["warnings"].append(str(pe))
            out["file_results"].append({"id": fid, "name": name, "kind": "password_required", "method": "text", "rows": 0, "flows": 0, "error": str(pe)})
            continue
        except ValueError as e:
            out["warnings"].append(str(e))
            out["file_results"].append({"id": fid, "name": name, "kind": "error", "method": "text", "rows": 0, "flows": 0, "error": str(e)})
            continue
        except Exception as e:
            out["warnings"].append(f"{name}: {e}")
            out["file_results"].append({"id": fid, "name": name, "kind": "error", "method": "text", "rows": 0, "flows": 0, "error": str(e)})
            continue

        out["warnings"].extend(r.get("warnings") or [])
        names_by_file[name] = (r.get("client") or {}).get("name") or ""
        dates_by_file[name] = (r.get("client") or {}).get("date") or ""
        for k, v in (r.get("client") or {}).items():
            if v and not out["client"].get(k):
                out["client"][k] = v
        if r.get("xirr") is not None and out["xirr"] is None:
            out["xirr"] = float(r["xirr"])
        if r.get("reported_invested") is not None and out.get("reported_invested") is None:
            out["reported_invested"], out["reported_value"] = float(r["reported_invested"]), float(r["reported_value"])
        if r.get("dashboard") and (not out["dashboard"] or not out["dashboard"].get("table")):
            out["dashboard"] = r["dashboard"]
            if r["dashboard"].get("since", {}).get("portfolio") is not None and out["xirr"] is None:
                out["xirr"] = float(r["dashboard"]["since"]["portfolio"])
        if r.get("rows"):
            # Deduplicate / enrich when both a summary report and a transaction report for the same folio+scheme are uploaded
            for new_row in r["rows"]:
                new_row["source_file"] = new_row.get("source_file") or name
                dup = next(
                    (ex for ex in out["rows"]
                     if ex.get("folio") not in (None, "", "-") and ex.get("folio") == new_row.get("folio")
                     and (ex.get("name", "").lower()[:20] == new_row.get("name", "").lower()[:20] or (ex.get("isin") and ex.get("isin") == new_row.get("isin")))),
                    None,
                )
                if dup is not None:
                    if new_row.get("asset_class") == "PMS" and dup.get("asset_class") == "PMS" and (
                            _iso_date(dup.get("to_date")) != _iso_date(new_row.get("to_date")) or abs(float(dup.get("value") or 0) - float(new_row.get("value") or 0)) > 0.5):
                        # two statements for one PMS account that disagree: the later as-on date wins (confirmed rule); equal or unknown dates keep the first, and the warning says so
                        d_old, d_new = _iso_date(dup.get("to_date")), _iso_date(new_row.get("to_date"))
                        msg = (f"PMS account {new_row.get('folio')}: {dup.get('source_file') or 'an earlier file'} (value {dup.get('value')}, as on {dup.get('to_date') or 'date not stated'}) and "
                               f"{name} (value {new_row.get('value')}, as on {new_row.get('to_date') or 'date not stated'}) disagree. ")
                        if d_old and d_new and d_new > d_old:
                            out["warnings"].append(msg + f"The later statement ({name}, as on {new_row.get('to_date')}) is used; the earlier one is superseded.")
                            out["factsheets"] = [f for f in out["factsheets"] if f.get("source") != str(new_row.get("name", ""))[:120]]  # its performance table goes with it
                            dup.clear()
                            dup.update(new_row)
                            continue
                        out["warnings"].append(msg + ("The earlier statement is kept because it is not older." if d_old and d_new else "The first file is kept because the as-on dates cannot be compared; remove one file or fix its date."))
                    if new_row.get("flows") and not dup.get("flows"):
                        dup["flows"] = new_row["flows"]
                        dup["lots"] = new_row.get("lots") or []
                    for fld in ("from_date", "to_date", "days", "inst", "flag", "isin", "code"):
                        if not dup.get(fld) and new_row.get(fld):
                            dup[fld] = new_row[fld]
                    if not dup.get("invested") and new_row.get("invested"):
                        dup["invested"] = new_row["invested"]
                        dup["investments"] = new_row["investments"]
                    if not dup.get("ann_ret") and new_row.get("ann_ret"):
                        dup["ann_ret"] = new_row["ann_ret"]
                else:
                    out["rows"].append(new_row)
            if not (out["client"]["name"] and out["client"]["date"]) and not from_bundle:
                out["warnings"].append(f"{name}: client name or date not detected; please verify them below.")
        if r.get("factsheets"):
            existing_src = {f["source"] for f in out["factsheets"]}
            out["factsheets"].extend(f for f in r["factsheets"] if f["source"] not in existing_src)
        flows_cnt = sum(len(x.get("flows") or []) for x in (r.get("rows") or []))
        rec_meta = {
            "id": fid, "name": name, "kind": r.get("kind") or "statement", "method": r.get("method") or "text",
            "rows": len(r.get("rows") or []), "flows": flows_cnt, "size": len(data), "error": None,
        }
        out["file_results"].append(rec_meta)
        if fid and not from_bundle and not any(sf.get("id") == fid for sf in out["source_files"]):
            out["source_files"].append({"id": fid, "name": name, "kind": rec_meta["kind"], "size": len(data), "holder": (r.get("client") or {}).get("name") or ""})

    # every row's value is as on its own statement's date, but the report values the portfolio as on one date: say so rather
    # than add an October PMS value to a November mutual-fund value in silence
    as_on = {d for d in (_iso_date(v) for v in dates_by_file.values()) if d}
    if len(as_on) > 1:
        out["warnings"].append("The statements are as on different dates (" + ", ".join(_fmt_date(d) for d in sorted(as_on))
                               + f"); every total is reported as on {_fmt_date(_iso_date(out['client']['date'])) or '?'} and mixes those dates.")
    names = {n for n in names_by_file.values() if n}
    if len(names) > 1:
        out["warnings"].append(f"Statements belong to different investors ({', '.join(sorted(names))}); the report is titled with the first and holds all of them.")
    if len({r.get("source_file") for r in out["rows"]}) > 1:
        out["xirr"] = None  # a statement's own XIRR covers only its holdings: recompute across every uploaded file
        out["reported_invested"] = None
    if out.get("reported_invested") is not None:
        # The provider's own headline is the source of truth; keep its difference from the row sums so later row edits still flow through.
        out["total_adj"] = {"invested": round(out["reported_invested"] - sum(r["invested"] for r in out["rows"]), 2),
                            "value": round(out["reported_value"] - sum(r["value"] for r in out["rows"]), 2)}
        if abs(out["total_adj"]["invested"]) > 1 or abs(out["total_adj"]["value"]) > 1:
            out["warnings"].append(f"The provider's headline differs from the sum of its own rows by invested ₹{out['total_adj']['invested']:,.2f} and value ₹{out['total_adj']['value']:,.2f}; the report follows the headline.")
    summarize(out)
    enrich_and_compute_matrices(out)
    out["warnings"] = list(dict.fromkeys(out["warnings"]))
    return out


# ---------- totals + PDF ----------

def summarize(data: dict[str, Any]) -> dict[str, Any]:
    """Recompute gain, weights and absolute returns from the (possibly edited) rows."""
    rows = data.get("rows", [])
    inv, val = sum(r["invested"] for r in rows), sum(r["value"] for r in rows)
    adj = data.get("total_adj") or {}
    inv_rows_val = val
    inv, val = inv + adj.get("invested", 0.0), val + adj.get("value", 0.0)
    wd = sum(r.get("div_payout", 0.0) for r in rows)
    for r in rows:
        r["weight"] = r["value"] / inv_rows_val * 100 if inv_rows_val else 0.0
        r["abs_ret"] = ((r["value"] + r.get("div_payout", 0.0)) / r["invested"] - 1) * 100 if r["invested"] else 0.0
    return {"invested": inv, "value": val, "gain": val + wd - inv, "abs_ret": ((val + wd) / inv - 1) * 100 if inv else 0.0,
            "investments": sum(r["investments"] for r in rows), "div_reinv": sum(r["div_reinv"] for r in rows), "div_payout": sum(r["div_payout"] for r in rows)}


rl_config.useA85 = 0  # raw binary streams: ASCII85-encoding annex JPEGs was ~85% of a warm build


@lru_cache(maxsize=16)
def _annex_jpegs(fid: str, name: str, data: bytes, pw: str) -> tuple:
    """Render + JPEG-encode a statement once; every preview rebuild reuses it (the slow part of a 20-page report)."""
    out = []
    pages = render_pages(data, scale=2.0, password=pw)
    for pim in pages[:20]:
        buf = io.BytesIO()
        pim.convert("RGB").save(buf, format="JPEG", quality=86)
        out.append((buf.getvalue(), *pim.size))
    return tuple(out), len(pages)  # the annex carries at most 20 pages; the caller states how many were left out


SECTION_KEYS = ("kpi", "summary", "pms", "holdings", "fy", "charts", "alloc", "heatmap", "cashflow", "benchmark", "risk", "stress", "transactions", "factsheets", "notes", "annex")
DEFAULT_SECTIONS = tuple(k for k in SECTION_KEYS if k != "transactions")  # the transaction report is long: opt-in


def build_client_report(data: dict[str, Any]) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import CondPageBreak, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    from reportlab.platypus import Image as RLImage

    if "matrices" not in data:
        enrich_and_compute_matrices(data)
    t, c = summarize(data), data["client"]
    mat = data.get("matrices") or {}
    tf = mat.get("timeframe") or {}
    navy = colors.HexColor("#0B2545")
    teal = colors.HexColor("#006F64")
    blue = colors.HexColor("#E8EEFB")
    soft = colors.HexColor("#F3F6FC")
    grey = colors.HexColor("#C9D2E3")
    ink = colors.HexColor("#1B2333")
    muted = colors.HexColor("#5B6577")

    lay = data.get("layout") or {}
    fs = float(lay.get("font_scale") or 1)  # whole-report text size
    mg = {k: float(v) for k, v in (lay.get("margins_mm") or {}).items()}
    indent = float(lay.get("indent_mm") or 0) * mm
    hidden_rows = {str(x).strip() for x in lay.get("hidden_rows") or []}
    edits = [(str(a), str(b)) for a, b in (lay.get("edits") or {}).items() if a]
    body = ParagraphStyle("cr", fontName=BODY_FONT, fontSize=7.2 * fs, leading=9.2 * fs, textColor=ink)
    bold = ParagraphStyle("crb", parent=body, fontName=BOLD_FONT)
    center = ParagraphStyle("crc", parent=body, alignment=1)
    center_b = ParagraphStyle("crcb", parent=center, fontName=BOLD_FONT)
    right = ParagraphStyle("crr", parent=body, alignment=2)
    right_b = ParagraphStyle("crrb", parent=right, fontName=BOLD_FONT)
    head = ParagraphStyle("crh", parent=bold, alignment=1, fontSize=6.6 * fs, leading=8.4 * fs, textColor=colors.white)
    head_l = ParagraphStyle("crhl", parent=head, alignment=0)
    sec_h = ParagraphStyle("crsh", parent=bold, fontSize=10.5 * fs, leading=14 * fs, textColor=navy, spaceBefore=6, spaceAfter=3, keepWithNext=1, leftIndent=indent)
    small = ParagraphStyle("crs", parent=body, fontSize=6.5 * fs, leading=8.5 * fs, textColor=muted, leftIndent=indent)

    def _edit(txt: str) -> str:  # user find/replace edits, applied to every generated text
        for a, b in edits:
            txt = txt.replace(a, b)
        return txt

    P = lambda s, st=body: Paragraph(xml_escape(_edit(str(s if s is not None else ""))), st)  # noqa: E731

    # Official Fund Horizon Logo
    logo = None
    try:
        if LOGO_PATH.exists():
            from PIL import Image as PILImage

            with PILImage.open(LOGO_PATH) as im:
                w, h = im.size
            width = 34 * mm
            height = width * h / w
            if height > 13 * mm:
                height = 13 * mm
                width = height * w / h
            logo = RLImage(str(LOGO_PATH), width=width, height=height)
            logo.hAlign = "LEFT"
    except Exception:
        logo = None

    val_date_str = c.get("date") or tf.get("valuation_date") or date.today().strftime("%d %b %Y")
    inc_str = c.get("inception") or tf.get("inception_date") or ""
    tf_summary = c.get("timeframe") or tf.get("summary") or (f"As on {val_date_str}")
    gen_at = tf.get("generated_at") or datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y, %H:%M IST")

    meta_parts = [f"Valuation Date: {val_date_str}"]
    if inc_str:
        meta_parts.append(f"Inception: {inc_str}")
    if c.get("pan"):
        meta_parts.append(f"PAN: {c['pan']}")
    tf_line = f"Timeframe: {tf_summary}" if tf_summary and tf_summary not in meta_parts[0] else ""

    left_title = [
        P("Portfolio Valuation Report - Consolidated & Folio Wise", ParagraphStyle("t", parent=bold, fontSize=14.5, leading=18, textColor=navy)),
        P(c.get("name") or "Valued Client", ParagraphStyle("n", parent=bold, fontSize=11, leading=14, textColor=ink)),
        P("  |  ".join(meta_parts), ParagraphStyle("d", parent=body, fontSize=8.0, leading=10.5, textColor=muted)),
        *([P(tf_line, ParagraphStyle("d2", parent=body, fontSize=8.0, leading=10.5, textColor=muted))] if tf_line else []),
    ]
    if logo is not None:
        left_block = Table([[logo, left_title]], colWidths=[36 * mm, 140 * mm])
        left_block.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
    else:
        left_block = left_title

    right_contact = f"ARN: {c.get('arn') or ARN.replace('ARN ', '')}" + (f"  |  Phone: {c['phone']}" if c.get("phone") else "")
    right_head = [
        P(FIRM, ParagraphStyle("f", parent=right_b, fontSize=13, leading=16, textColor=navy)),
        P(right_contact, ParagraphStyle("a", parent=right, fontSize=8.0, textColor=ink)),
        P("AMFI Registered Mutual Fund Distributor", ParagraphStyle("m", parent=right, fontSize=7.8, textColor=teal)),
        P(f"Generated: {gen_at}", ParagraphStyle("g", parent=right, fontSize=7.0, textColor=muted)),
    ]
    top = Table([[left_block, right_head]], colWidths=[176 * mm, 101 * mm])
    top.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, 0), 1.2, teal), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))

    # Top KPI Banner (6 cards: Invested, Current Value, Gain/Loss, Absolute Return, XIRR, Timeframe / Holdings)
    gain_v = t["gain"]
    kp = [
        ("INVESTED AMOUNT", "₹" + ind(t["invested"])),
        ("CURRENT VALUE", "₹" + ind(t["value"])),
        ("UNREALISED GAIN / (LOSS)", ("+" if gain_v >= 0 else "") + "₹" + ind(gain_v)),
        ("ABSOLUTE RETURN", f"{ind(t['abs_ret'])}%"),
        ("ANNUALISED RETURN (XIRR)", "-" if data.get("xirr") is None else f"{ind(data['xirr'])}% p.a."),
        ("HOLDINGS & TIMEFRAME", f"{len(data.get('rows') or [])} schemes" + (f" · {tf['span_short']}" if tf.get("span_short") else "")),
    ]
    kpi = Table([[[P(k, ParagraphStyle("kl", parent=bold, fontSize=6.2, textColor=muted)), P(v, ParagraphStyle("kv", parent=bold, fontSize=11.5, leading=15, textColor=navy))] for k, v in kp]],
                colWidths=[46.1 * mm] * 6)
    kpi.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), blue), ("ROUNDEDCORNERS", [5, 5, 5, 5]), ("LINEAFTER", (0, 0), (-2, -1), 3, colors.white),
                             ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6), ("LEFTPADDING", (0, 0), (-1, -1), 7)]))

    # Section 1: Consolidated Holdings Valuation Table (with Investment Period / Timeframe column)
    cols = [
        "S. No", "Scheme / Security Name", "Folio / Account", "Investment Period & Timeframe",
        "Total Invested (₹) (A+B)", "Investments (₹) (A)", "Div. Reinv. (B)", "Div. Payout",
        "Units / Qty", "Current NAV (₹)", "Current Market Value (₹)", "Weight (%)", "Abs. Ret (%)", "Ann. Ret / XIRR (%)",
    ]
    rows = [[P(h, head_l if idx in (1, 2, 3) else head) for idx, h in enumerate(cols)]]
    for i, r in enumerate(data["rows"], 1):
        prd = r.get("period") or _period_label(r.get("from_date") or "", r.get("to_date") or "", r.get("days"), str(r.get("inst") or "")) or "-"
        cat_sub = r.get("category") or r.get("asset_class") or ""
        name_txt = r["name"] + (f" {r['flag']}" if r.get("flag") else "")
        if cat_sub and cat_sub not in name_txt:
            name_cell = Paragraph(f"<b>{xml_escape(name_txt)}</b><br/><font size='6.0' color='#5B6577'>{xml_escape(cat_sub)}</font>", body)
        else:
            name_cell = P(name_txt)
        rows.append([
            P(str(i), right),
            name_cell,
            P(r.get("folio") or "-"),
            P(prd, center),
            *[P(ind(r.get(k, 0.0)), right) for k in ("invested", "investments", "div_reinv", "div_payout", "units", "nav", "value")],
            P(f"{r.get('weight', 0.0):.2f}%", right),
            P(f"{r.get('abs_ret', 0.0):.2f}%", right),
            P(f"{r.get('ann_ret', 0.0):.2f}%", right_b),
        ])
    rows.append([
        P(""), P("Grand Total", bold), P(""), P(tf.get("span_short") or tf_summary[:28] or "-", center_b),
        P(ind(t["invested"]), right_b), P(ind(t["investments"]), right_b), P(ind(t["div_reinv"]), right_b), P(ind(t["div_payout"]), right_b),
        P(""), P(""), P(ind(t["value"]), right_b), P("100.00%", right_b), P(f"{t['abs_ret']:.2f}%", right_b),
        P("NA" if data.get("xirr") is None else f"{data['xirr']:.2f}%", right_b),
    ])
    # Total width = 277 mm
    widths = [7, 46, 19, 25, 22, 21, 16, 14, 18, 15, 24, 16, 16, 18]
    table = Table(rows, colWidths=[w * mm for w in widths], repeatRows=1)
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.35, grey),
        ("BACKGROUND", (0, 0), (-1, 0), navy),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, soft]),
        ("BACKGROUND", (0, -1), (-1, -1), blue),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 2.5), ("RIGHTPADDING", (0, 0), (-1, -1), 2.5),
    ]))

    # data["sections"] = the keys to print, in print order (None = DEFAULT_SECTIONS). cut() files what was built since the
    # last cut under its key; the story is assembled from those chunks at the end, so order and selection are the caller's.
    order = [k for k in dict.fromkeys(data["sections"] if data.get("sections") is not None else DEFAULT_SECTIONS) if k in SECTION_KEYS]
    on = lambda k: k in order  # noqa: E731
    cur: list[Any] = ["", 0]
    chunks: dict[str, list[Any]] = {}

    def cut(nxt: str) -> None:
        if cur[0]:
            chunks[cur[0]] = story[cur[1]:]
            del story[cur[1]:]
        cur[:] = [nxt, len(story)]


    def summary_block() -> list[Any]:
        """Asset-class summary (MF / PMS / Stock): invested, withdrawn, value, gain and since-inception XIRR, plus the data gaps."""
        from app.report.fy_matrix import _cls

        fy_ = mat.get("fy") or {}
        grp: dict[str, dict[str, float]] = {}
        for r in data["rows"]:
            g = grp.setdefault(_cls(r), {"n": 0, "inv": 0.0, "wd": 0.0, "val": 0.0})
            g["n"] += 1; g["inv"] += float(r.get("invested") or 0); g["wd"] += float(r.get("div_payout") or 0); g["val"] += float(r.get("value") or 0)  # noqa: E702
        if len(grp) == 1:  # one class: its line is the total, including the provider-headline adjustment
            g1 = next(iter(grp.values())); g1["inv"], g1["val"] = t["invested"], t["value"]
        dmy = lambda iso: f"{iso[8:10]}-{iso[5:7]}-{iso[:4]}" if re.fullmatch(r"\d{4}-\d{2}-\d{2}", iso or "") else (iso or "-")  # noqa: E731
        sty = lambda total: TableStyle([("GRID", (0, 0), (-1, -1), 0.35, grey), ("BACKGROUND", (0, 0), (-1, 0), navy), *([("BACKGROUND", (0, -1), (-1, -1), blue)] if total else []),  # noqa: E731
                                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)])
        pct_ = lambda v: "-" if v is None else f"{v:.2f}%"  # noqa: E731
        items: list[Any] = []

        def class_table(k: str, title: str, total_lbl: str) -> None:
            """Mutual-fund / direct-equity summary: one table per asset class, never mixed with PMS."""
            g = grp[k]
            hdr = ["Scheme group", "Holdings", "Invested (₹)", "Withdrawn (₹)", "Current value (₹)", "Gain / (loss) (₹)", "Absolute return", "XIRR since inception"]
            out = [[P(h, head_l if i == 0 else head) for i, h in enumerate(hdr)]]
            if k == "MF" and data.get("mf_split"):  # one line per uploaded statement file, above the class total
                files = list(dict.fromkeys(r.get("source_file") or "" for r in data["rows"] if _cls(r) == "MF"))
                for f in files if len(files) > 1 else []:
                    fr = [r for r in data["rows"] if _cls(r) == "MF" and (r.get("source_file") or "") == f]
                    inv, wd, val = (sum(float(r.get(c) or 0) for r in fr) for c in ("invested", "div_payout", "value"))
                    gain = val + wd - inv
                    out.append([P(str((data.get("mf_labels") or {}).get(f) or f or "Unnamed file")[:120], body), P(str(len(fr)), center), P(ind(inv, 0), right), P(ind(wd, 0), right),
                                P(ind(val, 0), right), P(ind(gain, 0), right), P(f"{gain / inv * 100:.2f}%" if inv else "-", right), P("-", right)])
            gain = g["val"] + g["wd"] - g["inv"]  # a withdrawal is returned money, so it counts as gain, not as a smaller investment
            out.append([P(total_lbl, bold), P(str(int(g["n"])), center), P(ind(g["inv"], 0), right_b), P(ind(g["wd"], 0), right_b), P(ind(g["val"], 0), right_b), P(ind(gain, 0), right_b),
                        P(f"{gain / g['inv'] * 100:.2f}%" if g["inv"] else "-", right_b), P(pct_((fy_.get("since") or {}).get(k)), right_b)])
            tb = Table(out, colWidths=[w * mm for w in (50, 20, 34, 30, 38, 34, 32, 39)], repeatRows=1)
            tb.setStyle(sty(True))
            dts = sorted({r["nav_date"] for r in data["rows"] if _cls(r) == k and r.get("nav_date")})
            on = f" — NAV as on {dmy(dts[-1])}" if dts else (f" — as on {dmy(_iso_date(data['client'].get('date')) or '')}" if _iso_date(data["client"].get("date")) else "")
            items.append(KeepTogether([P(title + on, sec_h), tb]))

        def pms_table() -> None:
            """PMS summary. Only figures the statement itself carries, each with its own date. Fact-sheet XIRR fields are not shown here:
            their mapping (as-on-date vs since-inception, source precedence) is not yet approved. Nothing is summed across different dates silently."""
            pr = [r for r in data["rows"] if r.get("asset_class") == "PMS"]
            fsrc = {str(f.get("source", "")).strip(" -"): f for f in data.get("factsheets") or []}

            def perf(r: dict[str, Any]) -> list[tuple[str, float]]:
                """The provider's 'Performance (IRR)' columns for this account, in printed order: [('1m', 4.31), ('Since 01/07/26', 12.29)]. Read as printed, never recalculated."""
                if sum(1 for x in pr if x["name"] == r["name"]) > 1:  # the performance table is keyed by provider + strategy: two accounts of one strategy cannot be told apart, so show none rather than the wrong one
                    return []
                for it in (fsrc.get(str(r["name"])[:120].strip(" -")) or {}).get("items", []):
                    if str(it.get("label", "")).endswith("returns (IRR)"):
                        return [(m[2], float(m[3])) for seg in str(it.get("value", "")).split(" | ") if (m := re.match(r"^(\s*)(.*?) (-?\d+(?:\.\d+)?)%$", seg))]
                return []

            hdr = ["Provider / strategy", "Account", "Inception", "As on (value date)", "Contribution (₹)", "Withdrawal (₹)", "Value on that date (₹)", "Profit / (loss) (₹)",
                   "XIRR as on date (latest period)", "XIRR since inception", "Source · period"]
            out = [[P(h, head_l if i < 2 else head) for i, h in enumerate(hdr)]]
            for r in pr:
                inv, wd, val = float(r.get("invested") or 0), float(r.get("div_payout") or 0), float(r.get("value") or 0)
                on = _iso_date(r.get("to_date")) or ""
                cols = perf(r)
                latest = next(((k, v) for k, v in cols if not k.lower().startswith("since")), None)  # first printed non-inception period (confirmed: as-on-date XIRR)
                incep = next(((k, v) for k, v in cols if k.lower().startswith("since")), None)
                if incep is None and r.get("ann_ret"):
                    incep = ("Since inception", float(r["ann_ret"]))  # statement's own headline figure when no performance table is attached
                when = f"as on {dmy(on)}" if on else "date not stated"
                src = " · ".join([f"As-on-date: {latest[0]} · {when}" if latest else "As-on-date: not available", f"Since inception: {incep[0]} · {when}" if incep else "Since inception: not available"])
                out.append([P(f"{r.get('provider') or r['name'].split(' - ')[0]} · {r['name'].split(' - ', 1)[-1]}", bold), P(r.get("folio") or "-"), P(dmy(r.get("from_date") or ""), center),
                            P(dmy(on) if on else "Date not stated", center_b), P(ind(inv, 0), right), P(ind(wd, 0), right), P(ind(val, 0), right_b), P(ind(val + wd - inv, 0), right),
                            P(pct_(latest[1] if latest else None), right_b), P(pct_(incep[1] if incep else None), right_b), P(src, small)])
            ons = sorted({_iso_date(r.get("to_date")) for r in pr if _iso_date(r.get("to_date"))})
            mixed = len(ons) > 1 or any(not _iso_date(r.get("to_date")) for r in pr)
            tc, tw, tv = (sum(float(r.get(c) or 0) for r in pr) for c in ("invested", "div_payout", "value"))
            # a total over accounts valued on different (or unknown) dates would blend dates: show it only when every account shares one as-on date
            out.append([P("Total PMS" if not mixed else "Total PMS (accounts have different value dates)", bold), P(f"{len(pr)} account(s)"), P(""), P(dmy(ons[0]) if not mixed and ons else "", center_b),
                        P(ind(tc, 0), right_b), P(ind(tw, 0), right_b), P(ind(tv, 0), right_b), P(ind(tv + tw - tc, 0), right_b), P(""), P(""), P("")])
            tb = Table(out, colWidths=[w * mm for w in (36, 20, 20, 20, 24, 20, 25, 23, 20, 20, 49)], repeatRows=1)
            tb.setStyle(sty(True))
            items.append(KeepTogether([P("PMS Summary" + (f" — as on {dmy(ons[0])}" if len(ons) == 1 and not mixed else " — see each account's own as-on date" if pr else ""), sec_h), tb,
                                       P("Each value is stated on its own as-on date; a value is never relabelled as current or as 31 March. XIRR figures are the provider\'s printed performance columns, not recalculated; the as-on-date figure is the first printed period (e.g. 1 month)." + pms_dates(pr), small)]))

        by_reason: dict[str, list[str]] = {}
        for y in fy_.get("years", []):
            for g in y.get("gaps", []):
                by_reason.setdefault(g, []).append(y["fy"])
        if "PMS" in grp:
            pms_table()
        if "MF" in grp:
            class_table("MF", "Mutual Fund Summary", "Total mutual funds")
        if "STOCK" in grp:
            class_table("STOCK", "Direct Equity Summary", "Total direct equity")
        if note := nav_note():
            items.append(P(note, small))
        if est := fy_.get("est"):
            items.append(P(f"Estimated, not reported: {len(est)} holding(s) have no dated transactions in the uploaded statements, so each is modelled as one purchase on the date implied by "
                           "the provider's XIRR. Their year-end values use AMFI NAV history; their new investments and the XIRR cells that include them are approximate.", small))
        if by_reason:
            yr = lambda ys: ys[0] if len(ys) == 1 else f"{ys[0]} to {ys[-1]} ({len(ys)} years)"  # noqa: E731
            items.append(P("Data gaps for investigation: " + " • ".join(f"{yr(ys)}: {g}" for g, ys in by_reason.items()), small))
        return items

    def pms_dates(pr: list[dict[str, Any]]) -> str:
        rep = _iso_date(data["client"].get("date"))
        off = [r for r in pr if r.get("to_date") and rep and r["to_date"] < rep]
        return "".join(f" {r['name'].split(' - ', 1)[-1]} is valued on {_fmt_date(r['to_date'])}, not on the report date {_fmt_date(rep)}." for r in off)

    def nav_note() -> str:
        """Schemes whose NAV is struck before the report date (e.g. a 27 Nov NAV in a 30 Nov report): listed, never hidden."""
        rep = _iso_date(data["client"].get("date"))
        off = [r for r in data["rows"] if r.get("asset_class") != "PMS" and r.get("nav_date") and rep and r["nav_date"] < rep]
        if not off:
            return ""
        by: dict[str, list[str]] = {}
        for r in off:
            by.setdefault(r["nav_date"], []).append(r["name"][:34])
        return "NAV date earlier than the report date: " + " • ".join(f"{_fmt_date(d)}: {', '.join(sorted(set(n)))}" for d, n in sorted(by.items()))

    def pms_block() -> list[Any]:
        """One line per PMS account: provider as printed in the statement, contribution, withdrawal, value as on its date."""
        pr = [r for r in data["rows"] if r.get("asset_class") == "PMS"]
        if not pr:
            return []
        hdr = ["Provider", "Strategy / account", "Inception", "Contribution (₹)", "Withdrawal (₹)", "Portfolio value (₹)", "Value as on", "Profit / (loss) (₹)", "Provider IRR"]
        dmy = lambda iso: f"{iso[8:10]}-{iso[5:7]}-{iso[:4]}" if re.fullmatch(r"\d{4}-\d{2}-\d{2}", iso or "") else (iso or "-")  # noqa: E731
        out = [[P(h, head_l if i < 2 else head) for i, h in enumerate(hdr)]]
        for r in pr:
            inv, wd, val = float(r.get("invested") or 0), float(r.get("div_payout") or 0), float(r.get("value") or 0)
            prov = r.get("provider") or (r["name"].split(" - ")[0] if " - " in r["name"] else "-")
            out.append([P(prov, bold), P(f"{r['name'].split(' - ', 1)[-1]} · {r.get('folio') or '-'}"), P(dmy(r.get("from_date")), center), P(ind(inv, 0), right), P(ind(wd, 0), right),
                        P(ind(val, 0), right_b), P(dmy(r.get("to_date")), center), P(ind(val + wd - inv, 0), right), P(f"{float(r.get('ann_ret') or 0):.2f}%", right_b)])
        tc, tw, tv = (sum(float(r.get(k) or 0) for r in pr) for k in ("invested", "div_payout", "value"))
        px = (mat.get("fy") or {}).get("since", {}).get("PMS") if len(pr) > 1 else None
        out.append([P("Total PMS", bold), P(f"{len(pr)} account(s)"), P(""), P(ind(tc, 0), right_b), P(ind(tw, 0), right_b), P(ind(tv, 0), right_b), P(""),
                    P(ind(tv + tw - tc, 0), right_b), P("-" if px is None else f"{px:.2f}%", right_b)])
        tb = Table(out, colWidths=[w * mm for w in (50, 55, 20, 30, 24, 32, 20, 28, 18)], repeatRows=1)
        tb.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.35, grey), ("BACKGROUND", (0, 0), (-1, 0), navy), ("BACKGROUND", (0, -1), (-1, -1), blue), ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, soft]),
                                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        return [KeepTogether([P("PMS Accounts", sec_h), tb, P("Contribution is the invested amount; withdrawals are shown apart and counted as money returned, so profit = value + withdrawal - contribution. "
                                                              "Value is as on the date shown. IRR is the provider's own figure since inception (not annualised under one year). "
                                                              "The portfolio XIRR places each PMS contribution on its inception date, because factsheets give no dated contributions." + pms_dates(pr), small)])]

    def transactions_block() -> list[Any]:
        """Dated transactions per folio for the chosen financial years only. Totals outside the choice are stated, not hidden,
        and each folio is reconciled to the statement's invested amount; a difference is shown, never smoothed."""
        from app.report.fy_matrix import _fy_key, fy_of

        iso = lambda d: bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(d)))  # noqa: E731
        dmy = lambda d: f"{d[8:10]}-{d[5:7]}-{d[:4]}"  # noqa: E731
        key = lambda d: _fy_key(fy_of(d))  # noqa: E731
        sel = data.get("txn_years")
        allfl = sorted((str(d)[:10], float(a)) for r in data["rows"] for d, a in (r.get("flows") or []) if iso(str(d)[:10]))
        yrs = sorted({key(d) for d, _ in allfl})
        shown = [y for y in yrs if sel is None or y in sel]
        title = f"Transaction Report — {'all years' if sel is None else 'FY ' + ', '.join(shown) if shown else 'no year selected'}" + (f" (statement history: FY {yrs[0]} to {yrs[-1]})" if yrs else "")
        out: list[Any] = [CondPageBreak(35 * mm), P(title, ParagraphStyle("tft", parent=sec_h, keepWithNext=0))]
        none = []
        for r in data["rows"]:
            fl = sorted((str(d)[:10], float(a)) for d, a in (r.get("flows") or []) if iso(str(d)[:10]))
            if not fl:
                none.append(r["name"])
                continue
            inc = [(d, a) for d, a in fl if sel is None or key(d) in sel]
            rest = [(d, a) for d, a in fl if (d, a) not in inc]
            buys, net = sum(a for _, a in fl if a > 0), sum(a for _, a in fl)
            inv = float(r.get("invested") or 0)
            sells = buys - net
            ok = abs(inv - buys) <= 1 or abs(inv - net) <= 1
            if sells > 1:  # with redemptions the statement's invested is the cost of units still held: not derivable from amounts alone
                ok, rec = True, (f"Includes redemptions of ₹{ind(sells, 0)}: the statement's invested ₹{ind(inv, 0)} is the cost of units still held, so it is not tied to the "
                                 f"₹{ind(buys, 0)} purchased here; verify against the source statement")
            else:
                rec = "Reconciles to the statement's invested amount" if ok else (
                    f"DOES NOT RECONCILE: statement invested ₹{ind(inv, 0)} vs transactions ₹{ind(buys, 0)} purchased (difference ₹{ind(inv - buys, 0)}); check the source")
            rows_ = [[P("Date", head_l), P("Type", head_l), P("Amount (₹)", head)]] + [
                [P(dmy(d)), P("Purchase" if a > 0 else "Redemption / withdrawal"), P(ind(a, 0), right)] for d, a in inc]
            rows_.append([P("Total shown", bold), P(f"{len(inc)} transactions", bold), P(ind(sum(a for _, a in inc), 0), right_b)])
            tb = Table(rows_, colWidths=[30 * mm, 60 * mm, 40 * mm], repeatRows=1, hAlign="LEFT")
            tb.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.35, grey), ("BACKGROUND", (0, 0), (-1, 0), navy), ("BACKGROUND", (0, -1), (-1, -1), blue),
                                    ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
            ctx = f"Not shown (outside the selected years): {len(rest)} transactions, net ₹{ind(sum(a for _, a in rest), 0)}. " if rest else ""
            head_p = ParagraphStyle("tfh", parent=bold, fontSize=8.2, spaceBefore=6)
            out += [CondPageBreak(35 * mm), P(f"{r['name']} · folio {r.get('folio') or '-'}", head_p), P(ctx + rec, ParagraphStyle("tfr", parent=small, textColor=colors.HexColor("#147A3D" if ok else "#B42318"))), tb]
        if none:
            out.append(P("No dated transactions in the uploaded statements for: " + "; ".join(none[:12]) + ("…" if len(none) > 12 else ""), ParagraphStyle("tfn", parent=small, spaceBefore=6)))
        return out

    story: list[Any] = [top]
    cut("kpi")
    kpi.spaceBefore = kpi.spaceAfter = 6  # spacing as flowable space, not Spacers: ReportLab drops space at a page top, a Spacer there can strand a blank page
    story += [kpi]
    cut("summary")
    story += summary_block()
    cut("pms")
    story += pms_block()
    cut("holdings")
    story += [P("1. Consolidated Portfolio Valuation — Folio & Holding Wise", sec_h), table]
    cut("fy")
    fy = mat.get("fy")
    if fy:
        taupe, peach, line = colors.HexColor("#ECE9E0"), colors.HexColor("#FCE9D9"), colors.HexColor("#B7B7B7")
        dmy = lambda iso: f"{iso[8:10]}-{iso[5:7]}-{iso[:4]}"  # noqa: E731
        num = lambda v: "-" if v is None else ind(v, 0)  # noqa: E731
        pct = lambda v: "-" if v is None else f"{v:.2f}"  # noqa: E731
        yrs = fy["years"]
        base = [("GRID", (0, 0), (-1, -1), 0.5, line), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6)]

        def fy_tbl(title, hdr, body_rows, widths, since=True, total=None):
            # drop rows the user removed, and (optionally) rows with no data at all: label + only "-" cells
            gone = lambda r: r[0].getPlainText().strip() in hidden_rows or (lay.get("hide_empty") and all(x.getPlainText().strip() in ("", "-") for x in r[1:]))  # noqa: E731
            body_rows = [r for i, r in enumerate(body_rows) if (since and i == 0) or not gone(r)]
            # drop a column whose every row is blank, "-" or zero (e.g. DEBT 0.00% in an all-equity book); its width goes to the kept columns
            def blank(x):
                s = x.getPlainText().replace("†", "").replace("%", "").replace(",", "").strip()
                try:
                    return s in ("", "-") or float(s) == 0
                except ValueError:
                    return False
            keep = [0] + [j for j in range(1, len(hdr)) if not all(blank(r[j]) for r in body_rows)]
            if len(keep) == 1:
                return []
            k = sum(widths[1:]) / sum(widths[j] for j in keep[1:])
            hdr, widths = [hdr[j] for j in keep], [widths[0]] + [widths[j] * k for j in keep[1:]]
            body_rows, total = [[r[j] for j in keep] for r in body_rows], total and [total[j] for j in keep]
            cells =[[P(h, center_b) if i else P(h, bold) for i, h in enumerate(hdr)]] + body_rows
            st = base + [("BACKGROUND", (0, 0), (-1, 0), taupe)]
            if since:
                st.append(("BACKGROUND", (0, 1), (-1, 1), peach))
            if total:
                cells.append(total)
                st.append(("BACKGROUND", (0, len(cells) - 1), (-1, len(cells) - 1), taupe))
            t_ = Table(cells, colWidths=[w * mm for w in widths], repeatRows=1, hAlign="LEFT")
            t_.setStyle(TableStyle(st))
            return [P(title, ParagraphStyle("fyt", parent=sec_h, fontSize=9.5, spaceBefore=8, keepWithNext=0)), t_]

        fh = fy.get("header") or {}
        dm = lambda iso: dmy(iso) if iso else "-"  # noqa: E731
        hb = [("Group Head Name :", c.get("name") or fh.get("group_head") or "-"), ("Family Member Name :", fh.get("family_member") or "All"), ("Category :", fh.get("category") or "All"),
              ("Inception Date :", dm(fy["inception"])), ("From Period :", dm(fy["from"])), ("To Period :", dm(fy["to"] or _iso_date(c.get("date"))))]
        mk = lambda y, key: " †" if key in y["rep"] else (" §" if key in y.get("part", []) else "")  # noqa: E731  (Google Sans has no ‡)
        hbox = Table([[P(k, bold), P(v)] for k, v in hb], colWidths=[77 * mm, 100 * mm], hAlign="LEFT")
        hbox.setStyle(TableStyle(base + [("BACKGROUND", (0, 0), (0, -1), taupe)]))
        sm = [[P("Since Inception", bold), P(""), P(""), P(pct(fy["since"].get("PORTFOLIO")), center_b)]] + [
            [P(y["fy"], bold), P(num(y["value"]) + mk(y, "value"), center), P(num(y["new"]) + mk(y, "new"), center), P(pct(y["xirr"]["PORTFOLIO"]) + mk(y, "xirr.PORTFOLIO"), center)] for y in yrs]
        sm_blk = fy_tbl("SUMMARY :", ["Financial Year", "Value As on 31/03", "New Investments", "XIRR"], sm, [77, 80, 80, 40],
                        total=[P("Net Investment:", bold), P(""), P(num(fy["net_new"]), center_b), P("")])
        rec_blk: list[Any] = []
        if fy.get("net_new") is not None and abs(t["invested"] - fy["net_new"]) > 1:
            bo = [y.get("bought") for y in yrs]
            so = [y.get("sold") for y in yrs]
            have = all(v is not None for v in bo + so)
            rows_ = ([[P("Purchases (all years)", bold), P(num(sum(bo)), center)], [P("Withdrawals / redemptions (all years)", bold), P(num(sum(so)), center)]] if have else [])
            rows_ += [[P("Net Investment (purchases - withdrawals)", bold), P(num(fy["net_new"]), center_b)], [P("Invested Amount (cost of units still held)", bold), P(num(t["invested"]), center_b)],
                      [P("Difference", bold), P(num(t["invested"] - fy["net_new"]), center_b)]]
            rt = Table(rows_, colWidths=[100 * mm, 50 * mm], hAlign="LEFT")
            rt.setStyle(TableStyle(base + [("BACKGROUND", (0, 0), (0, -1), taupe)]))
            rec_blk = [P("Net Investment vs Invested Amount :", ParagraphStyle("fyr", parent=sec_h, fontSize=9.5, spaceBefore=8)), rt,
                       P("Invested Amount is the cost of the units still held. Net Investment is cash put in less cash taken out, so a redeemed unit adds its cost to purchases and its sale "
                         "proceeds to withdrawals. The difference is therefore the gain (or loss) already taken out through redemptions, plus any dividends reinvested.", small)]
        cls = ["PORTFOLIO", "MF", "PMS", "STOCK"]
        lbl = {"PORTFOLIO": "Portfolio", "MF": "MF", "PMS": "PMS", "STOCK": "STOCK"}
        xr = [[P("Since Inception", bold)] + [P(pct(fy["since"].get(g)) + (" †" if g in fy.get("since_rep", []) else ""), center) for g in cls]] + [
            [P(y["fy"], bold)] + [P(pct(y["xirr"].get(g)) + mk(y, f"xirr.{g}"), center) for g in cls] for y in yrs]
        xr_blk = fy_tbl("XIRR :", ["FINANCIAL YEAR"] + [lbl[g] for g in cls], xr, [77] + [200 / len(cls)] * len(cls))
        from app.report.fy_matrix import CLASS_LABEL, CLASS_ORDER

        ab = [b for b in CLASS_ORDER if any((y["alloc"] or {}).get(b) for y in yrs)] or ["EQUITY"]  # classes that hold anything; empty ones are not printed
        al = [[P(y["fy"], bold)] + [P(("-" if not y["alloc"] or y["alloc"].get(b) is None else f"{y['alloc'][b]:.2f}%") + mk(y, "alloc"), center) for b in ab] for y in yrs]
        al_blk = fy_tbl("Asset Allocation Movement :", ["FINANCIAL YEAR"] + [CLASS_LABEL[b].upper() for b in ab], al, [77] + [200 / len(ab)] * len(ab), since=False)
        subs = list(dict.fromkeys(k for y in yrs for k in (y.get("alloc_sub") or {})))
        sy = [y for y in yrs if y.get("alloc_sub")]
        sb_blk = fy_tbl("Allocation by Category :", ["CATEGORY"] + [y["fy"] for y in sy], [[P(k, bold)] + [P(f"{y['alloc_sub'][k]:.2f}%" if k in y["alloc_sub"] else "-", center) for y in sy] for k in subs],
                        [77] + [200 / len(sy)] * len(sy), since=False) if subs and sy else []
        note = ("Value As on 31/03 = units held x AMFI month-end NAV (last row: as on the report date). "
                + ("Units are taken lot-by-lot from the uploaded statement. " if fy["exact"] else "Where a statement gives no lot units, units are rebuilt from dated transactions and NAV. ")
                + '"-" = history for that holding is not in the uploaded statements; nothing is estimated unless the report says so below the Portfolio Summary. XIRR for the first and last (part) years is annualised.'
                + (" † = as reported in the uploaded provider FY dashboard (PMS / stock history); figures without † are calculated from the statements." if fy.get("reported") else "")
                + (" § = the schemes that could be valued on that date only, NOT the whole portfolio: " + "; ".join(fy["partial"])
                   + " could not be valued then." if fy.get("partial") else ""))
        # tables may split across pages (header row repeats); CondPageBreak only starts a new page when a title would be stranded
        story += [CondPageBreak(50 * mm), P("Financial-Year Summary", sec_h), hbox, CondPageBreak(45 * mm), *sm_blk, *rec_blk, CondPageBreak(45 * mm), *xr_blk,
                  CondPageBreak(45 * mm), *al_blk, *([CondPageBreak(40 * mm), *sb_blk, P("Classes follow the scheme's recorded SEBI category and name; a fund that cannot be placed is listed as Other / Unclassified, never guessed. PMS and direct equity are shown as their own classes.", small)] if sb_blk else []), P(note, ParagraphStyle("fyn", parent=small, spaceBefore=4))]
        if any(y.get("gaps") for y in yrs):
            story.append(P("Data gaps for investigation: see the Portfolio Summary section; empty cells above are not estimated.", small))

    cut("charts")
    # Section 1B: Visual Portfolio Analytics & Graphs (2x2 Grid of Matplotlib Charts)
    charts_b64 = mat.get("charts") or build_report_charts(data)
    if charts_b64:
        chart_cells: list[Any] = []
        for ck in ("category_valuation", "allocation_donut", "benchmark_bars", "trend_or_alpha"):
            b64 = charts_b64.get(ck)
            if not b64:
                continue
            try:
                raw_png = base64.b64decode(b64)
                from PIL import Image as PILImage

                with PILImage.open(io.BytesIO(raw_png)) as pim:
                    pw, ph = pim.size
                cw = 134 * mm
                ch = cw * ph / max(pw, 1)
                if ch > 62 * mm:
                    ch = 62 * mm
                    cw = ch * pw / max(ph, 1)
                chart_cells.append(RLImage(io.BytesIO(raw_png), width=cw, height=ch))
            except Exception:
                continue
        if chart_cells:
            grid_rows = []
            for idx_c in range(0, len(chart_cells), 2):
                left_c = chart_cells[idx_c]
                right_c = chart_cells[idx_c + 1] if idx_c + 1 < len(chart_cells) else P("")
                grid_rows.append([left_c, P(""), right_c])
            c_grid = Table(grid_rows, colWidths=[136 * mm, 5 * mm, 136 * mm])
            c_grid.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("BOX", (0, 0), (0, -1), 0.35, grey),
                ("BOX", (2, 0), (2, -1), 0.35, grey),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story += [KeepTogether([P("1B. Visual Portfolio Analytics & Performance Graphs", sec_h), c_grid])]

    cut("alloc")
    # Section 2: Asset Class & Category Allocation Matrices (side-by-side)
    alloc_asset = mat.get("asset_allocation") or []
    alloc_cat = mat.get("category_allocation") or []
    if alloc_asset or alloc_cat:
        def _alloc_tbl(title_col: str, items: list[dict[str, Any]], w_total: float) -> Table:
            hdr = [P(title_col, head_l), P("Schemes", head), P("Invested (₹)", head), P("Current Value (₹)", head), P("Gain / Loss (₹)", head), P("Weight %", head), P("Abs. Ret %", head)]
            arows = [hdr]
            for it in items[:10]:
                arows.append([
                    P(it["name"], bold), P(str(it["count"]), center),
                    P(ind(it["invested"]), right), P(ind(it["value"]), right),
                    P(ind(it["gain"]), right), P(f"{it['weight']:.2f}%", right), P(f"{it['abs_ret']:.2f}%", right),
                ])
            cw = [w_total * x for x in (0.26, 0.09, 0.17, 0.17, 0.15, 0.08, 0.08)]
            at = Table(arows, colWidths=cw, repeatRows=1)
            at.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.35, grey),
                ("BACKGROUND", (0, 0), (-1, 0), navy),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, soft]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
                ("LEFTPADDING", (0, 0), (-1, -1), 2.5), ("RIGHTPADDING", (0, 0), (-1, -1), 2.5),
            ]))
            return at

        t_asset = _alloc_tbl("Asset Class", alloc_asset, 136 * mm) if alloc_asset else P("")
        t_cat = _alloc_tbl("Category Breakdown", alloc_cat, 136 * mm) if alloc_cat else P("")
        side = Table([[t_asset, P(""), t_cat]], colWidths=[136 * mm, 5 * mm, 136 * mm])
        side.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        story += [KeepTogether([P("2. Asset Allocation & Category Matrix", sec_h), side])]

    cut("heatmap")
    # Section 2: ValueMetrics-Style Category-Wise Flows & AUM Heatmap Matrix (Image 1 style)
    cfm = mat.get("category_flow_matrix") or {}
    cfm_groups = cfm.get("groups") or []
    if cfm_groups:
        all_gross = [r["gross_invested"] for g in cfm_groups for r in g["rows"]]
        all_gain = [r["net_gain"] for g in cfm_groups for r in g["rows"]]
        all_val = [r["current_value"] for g in cfm_groups for r in g["rows"]]
        all_cnt = [float(r["schemes_count"]) for g in cfm_groups for r in g["rows"]]
        all_avg = [r["avg_value"] for g in cfm_groups for r in g["rows"]]

        cf_hdr_top = [
            P("Sr", head), P("Category Name / Holdings (₹)", head_l),
            P("Gross Invested Capital", head), P("", head),
            P("Net Unrealised Gain / Flow", head), P("", head),
            P(f"Current Valuation ({val_date_str})", head), P("", head),
            P("No. of Schemes", head), P("Avg. Scheme Value (₹)", head), P("Abs. Return %", head),
        ]
        cf_hdr_sub = [
            P("", head), P("", head_l),
            P("Invested (₹)", head), P("% to Asset Class", head),
            P("Net Gain (₹)", head), P("% of Gain", head),
            P("Market Value (₹)", head), P("% to Portfolio", head),
            P("", head), P("", head), P("", head),
        ]
        cf_rows: list[list[Any]] = [cf_hdr_top, cf_hdr_sub]
        cf_styles: list[tuple] = [
            ("GRID", (0, 0), (-1, -1), 0.35, grey),
            ("SPAN", (0, 0), (0, 1)), ("SPAN", (1, 0), (1, 1)),
            ("SPAN", (2, 0), (3, 0)), ("SPAN", (4, 0), (5, 0)), ("SPAN", (6, 0), (7, 0)),
            ("SPAN", (8, 0), (8, 1)), ("SPAN", (9, 0), (9, 1)), ("SPAN", (10, 0), (10, 1)),
            ("BACKGROUND", (0, 0), (1, 1), colors.HexColor("#274E13")),
            ("BACKGROUND", (2, 0), (3, 1), colors.HexColor("#274E13")),
            ("BACKGROUND", (4, 0), (5, 1), colors.HexColor("#0B5394")),
            ("BACKGROUND", (6, 0), (7, 1), colors.HexColor("#38761D")),
            ("BACKGROUND", (8, 0), (10, 1), colors.HexColor("#5B6577")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
            ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ]
        r_cursor = 2
        for g in cfm_groups:
            for r in g["rows"]:
                ng = r["net_gain"]
                ng_str = f"({ind(abs(ng), 0)})" if ng < 0 else ind(ng, 0)
                cf_rows.append([
                    P(str(r["sr"]), center),
                    P(r["category"]),
                    P(ind(r["gross_invested"], 0), right),
                    P(f"{r['gross_share_pct']:.0f}%", center),
                    P(ng_str, right),
                    P(f"{r['net_gain_share_pct']:.0f}%", center),
                    P(ind(r["current_value"], 0), right),
                    P(f"{r['portfolio_share_pct']:.0f}%", center),
                    P(str(r["schemes_count"]), center),
                    P(ind(r["avg_value"], 0), right),
                    P(f"{r['abs_ret']:+.1f}%", right_b),
                ])
                c_g = colors.HexColor(heat_color(r["gross_invested"], all_gross))
                c_n = colors.HexColor(heat_color(r["net_gain"], all_gain))
                c_v = colors.HexColor(heat_color(r["current_value"], all_val))
                c_cnt = colors.HexColor(heat_color(float(r["schemes_count"]), all_cnt))
                c_avg = colors.HexColor(heat_color(r["avg_value"], all_avg))
                cf_styles += [
                    ("BACKGROUND", (2, r_cursor), (3, r_cursor), c_g),
                    ("BACKGROUND", (4, r_cursor), (5, r_cursor), c_n),
                    ("BACKGROUND", (6, r_cursor), (7, r_cursor), c_v),
                    ("BACKGROUND", (8, r_cursor), (8, r_cursor), c_cnt),
                    ("BACKGROUND", (9, r_cursor), (9, r_cursor), c_avg),
                ]
                r_cursor += 1
            sub = g["subtotal"]
            s_ng = sub["net_gain"]
            cf_rows.append([
                P(""), P(g["total_label"], bold),
                P(ind(sub["gross_invested"], 0), right_b), P("100%", center_b),
                P(f"({ind(abs(s_ng), 0)})" if s_ng < 0 else ind(s_ng, 0), right_b), P("", center_b),
                P(ind(sub["current_value"], 0), right_b), P("", center_b),
                P(str(sub["schemes_count"]), center_b), P(ind(sub["avg_value"], 0), right_b),
                P(f"{sub['abs_ret']:+.1f}%", right_b),
            ])
            cf_styles.append(("BACKGROUND", (0, r_cursor), (-1, r_cursor), soft))
            r_cursor += 1

        gt = cfm.get("grand_total") or {}
        gt_ng = float(gt.get("net_gain") or 0.0)
        head_r = ParagraphStyle("crhr", parent=head, alignment=2)
        cf_rows.append([
            P("", head), P(gt.get("label") or "Total Portfolio", head_l),
            P(ind(gt.get("gross_invested"), 0), head_r), P("", head),
            P(f"({ind(abs(gt_ng), 0)})" if gt_ng < 0 else ind(gt_ng, 0), head_r), P("", head),
            P(ind(gt.get("current_value"), 0), head_r), P("100%", head),
            P(str(gt.get("schemes_count") or len(data["rows"])), head),
            P(ind(gt.get("avg_value"), 0), head_r),
            P(f"{float(gt.get('abs_ret') or 0.0):+.1f}%", head_r),
        ])
        cf_styles += [
            ("BACKGROUND", (0, r_cursor), (3, r_cursor), colors.HexColor("#274E13")),
            ("BACKGROUND", (4, r_cursor), (5, r_cursor), colors.HexColor("#0B5394")),
            ("BACKGROUND", (6, r_cursor), (10, r_cursor), colors.HexColor("#5B6577")),
        ]
        cf_widths = [9, 58, 26, 17, 26, 17, 28, 17, 18, 26, 20]
        cf_tbl = Table(cf_rows, colWidths=[w * mm for w in cf_widths], repeatRows=2)
        cf_tbl.setStyle(TableStyle(cf_styles))
        story += [P("2B. Category-Wise Flows, Net Gains & Valuation Matrix (Heatmap)", sec_h), cf_tbl]

    cut("cashflow")
    # Section 3B: Monthly / Period Cash-Flow & Registration Trend + Category x Month Heatmap (Images 2 & 3 style)
    m_trend = mat.get("monthly_trend") or []
    if len(m_trend) >= 2:
        all_act = [float(m["active_holdings"]) for m in m_trend]
        all_gin = [m["gross_inflow"] for m in m_trend]
        all_cum = [m["cum_invested"] for m in m_trend]
        all_npct = [m["net_addition_pct"] for m in m_trend]

        mt_hdr_top = [
            P("Month", head),
            P("Activity & Instalment Counts", head), P("", head), P("", head), P("", head),
            P("Capital Flows (₹)", head), P("", head),
            P("% of Portfolio Capital", head), P("", head), P("", head),
        ]
        mt_hdr_sub = [
            P("", head),
            P("Active Schemes", head), P("Purchases / SIPs", head), P("Redemptions", head), P("Net Additions", head),
            P("Cumulative Invested", head), P("Gross Inflow", head),
            P("Inflow %", head), P("Outflow %", head), P("Net Addition %", head),
        ]
        mt_rows: list[list[Any]] = [mt_hdr_top, mt_hdr_sub]
        mt_styles: list[tuple] = [
            ("GRID", (0, 0), (-1, -1), 0.35, grey),
            ("SPAN", (0, 0), (0, 1)), ("SPAN", (1, 0), (4, 0)), ("SPAN", (5, 0), (6, 0)), ("SPAN", (7, 0), (9, 0)),
            ("BACKGROUND", (0, 0), (6, 1), navy),
            ("BACKGROUND", (7, 0), (9, 1), colors.HexColor("#0B5394")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 2.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2),
        ]
        for idx_m, m in enumerate(m_trend, 2):
            mt_rows.append([
                P(m["month"], center_b),
                P(str(m["active_holdings"]), center_b),
                P(str(m["inflow_count"]), center),
                P(str(m["outflow_count"]), center),
                P(f"{m['net_count']:+d}" if m["outflow_count"] else str(m["net_count"]), center),
                P(ind(m["cum_invested"], 0), right),
                P(ind(m["gross_inflow"], 0), right_b),
                P(f"{m['inflow_pct']:.1f}%", center_b),
                P(f"{m['outflow_pct']:.1f}%", center),
                P(f"{m['net_addition_pct']:+.1f}%", center_b),
            ])
            mt_styles += [
                ("BACKGROUND", (1, idx_m), (1, idx_m), colors.HexColor(heat_color(float(m["active_holdings"]), all_act))),
                ("BACKGROUND", (5, idx_m), (5, idx_m), colors.HexColor(heat_color(m["cum_invested"], all_cum))),
                ("BACKGROUND", (6, idx_m), (6, idx_m), colors.HexColor(heat_color(m["gross_inflow"], all_gin))),
                ("BACKGROUND", (9, idx_m), (9, idx_m), colors.HexColor(heat_color(m["net_addition_pct"], all_npct))),
            ]
        mt_widths = [22, 23, 25, 23, 23, 36, 35, 28, 28, 34]
        mt_tbl = Table(mt_rows, colWidths=[w * mm for w in mt_widths], repeatRows=2)
        mt_tbl.setStyle(TableStyle(mt_styles))
        story += [P("2C. Period Investment & SIP Cash-Flow Trend Matrix", sec_h), mt_tbl]

    hm_mat = mat.get("category_monthly_heatmap") or {}
    hm_months = hm_mat.get("months") or []
    hm_rows_data = hm_mat.get("rows") or []
    if len(hm_months) >= 2 and hm_rows_data:
        hm_hdr = [P("Sr", head), P("Category / Gross Inflow (₹)", head_l)] + [P(m_lbl, head) for m_lbl in hm_months] + [P("Total (₹)", head)]
        hm_tbl_rows: list[list[Any]] = [hm_hdr]
        all_cell_vals = [float(v) for r in hm_rows_data for v in (r.get("cells") or {}).values()]
        hm_styles: list[tuple] = [
            ("GRID", (0, 0), (-1, -1), 0.35, grey),
            ("BACKGROUND", (0, 0), (-1, 0), navy),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 2.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2),
        ]
        for r_idx, hr in enumerate(hm_rows_data, 1):
            row_c = [P(str(hr["sr"]), center), P(hr["category"], bold)]
            for c_idx, m_lbl in enumerate(hm_months, 2):
                v = float((hr.get("cells") or {}).get(m_lbl) or 0.0)
                row_c.append(P(ind(v, 0) if v > 0 else "-", right if v > 0 else center))
                hm_styles.append(("BACKGROUND", (c_idx, r_idx), (c_idx, r_idx), colors.HexColor(heat_color(v, all_cell_vals))))
            row_c.append(P(ind(hr.get("total") or 0.0, 0), right_b))
            hm_tbl_rows.append(row_c)
        col_tots = hm_mat.get("column_totals") or {}
        tot_r = [P(""), P("Total Inflows", bold)] + [P(ind(col_tots.get(m_lbl, 0.0), 0), right_b) for m_lbl in hm_months] + [P(ind(hm_mat.get("grand_total") or 0.0, 0), right_b)]
        hm_tbl_rows.append(tot_r)
        hm_styles.append(("BACKGROUND", (0, len(hm_tbl_rows) - 1), (-1, len(hm_tbl_rows) - 1), blue))
        m_w = max(14.0, min(22.0, (277.0 - 8.0 - 48.0 - 25.0) / max(len(hm_months), 1)))
        hm_widths = [8.0, 48.0] + [m_w] * len(hm_months) + [25.0]
        hm_tbl = Table(hm_tbl_rows, colWidths=[w * mm for w in hm_widths], repeatRows=1)
        hm_tbl.setStyle(TableStyle(hm_styles))
        story += [P("2D. Monthly Category-Wise Gross Inflow Trend (Heatmap)", sec_h), hm_tbl]

    cut("benchmark")
    # Section 3: 4-Index Nifty Benchmark Comparison Matrix (Same-Instalment XIRR)
    cmp_ = mat.get("compare") or {}
    m_rows = cmp_.get("matrix_rows") or []
    idx_tots = cmp_.get("index_totals") or {}
    if m_rows and idx_tots:
        p_key = cmp_.get("primary_bench_key") or "n500"
        m_hdr = [
            P("Fund", head_l), P("Investment Period", head), P("Your Return", head),
            P("Nifty 50" + ("*" if p_key == "n50" else ""), head),
            P("Nifty 500 TRI" + ("*" if p_key == "n500" else ""), head),
            P("Nifty Midcap 150 TRI" + ("*" if p_key == "mid150" else ""), head),
            P("Nifty Smallcap 250 TRI" + ("*" if p_key == "small250" else ""), head),
            P("Official SEBI Benchmark", head_l),
            P("Indices Beaten", head),
        ]
        b_rows = [m_hdr]
        for mr in m_rows:
            cells = mr.get("cells") or {}
            row_cells = [P(mr.get("name") or "-", bold), P(mr.get("period") or "-", center), P(f"{mr.get('ret', 0.0):.2f}%", right_b)]
            for ik in ("n50", "n500", "mid150", "small250"):
                c_obj = cells.get(ik)
                if c_obj and c_obj.get("idx") is not None:
                    lead = float(c_obj.get("lead") or 0.0)
                    col_hex = "#147A3D" if lead >= 0 else "#B42318"
                    sign = "+" if lead >= 0 else ""
                    row_cells.append(Paragraph(f"{c_obj['idx']:.2f}%  <font color='{col_hex}'><b>({sign}{lead:.2f}%)</b></font>", center))
                else:
                    row_cells.append(P("-", center))
            row_cells.append(P(mr.get("bench_label") or "-"))
            row_cells.append(P(f"{mr.get('beaten', 0)} of 4", center_b))
            b_rows.append(row_cells)

        # Total portfolio row
        tot_cells = [P("Total Portfolio (Same Instalments)", bold), P(tf.get("span_short") or tf_summary[:26] or "-", center_b), P(f"{cmp_.get('portfolio_xirr') or data.get('xirr') or 0.0:.2f}%", right_b)]
        for ik in ("n50", "n500", "mid150", "small250"):
            tc = idx_tots.get(ik)
            if tc and tc.get("idx") is not None:
                lead = float(tc.get("lead") or 0.0)
                col_hex = "#147A3D" if lead >= 0 else "#B42318"
                sign = "+" if lead >= 0 else ""
                tot_cells.append(Paragraph(f"<b>{tc['idx']:.2f}%  <font color='{col_hex}'>({sign}{lead:.2f}%)</font></b>", center))
            else:
                tot_cells.append(P("-", center_b))
        tot_cells.append(P(cmp_.get("primary_bench_label") or "Nifty 500 TRI", bold))
        tot_cells.append(P(f"{cmp_.get('indices_beaten', 0)} of 4", center_b))
        b_rows.append(tot_cells)

        # Equivalent index value today row
        val_cells = [P("Equivalent Index Value Today (₹)", bold), P(f"Invested ₹{ind(cmp_.get('total_invested') or t['invested'], 0)}", center), P("₹" + ind(cmp_.get("total_value") or t["value"], 0), right_b)]
        for ik in ("n50", "n500", "mid150", "small250"):
            tc = idx_tots.get(ik)
            val_cells.append(P("₹" + ind(tc["val"], 0) if tc and tc.get("val") else "-", center_b))
        ahead_500 = float(cmp_.get("ahead_inr_500") or 0.0)
        val_cells.append(P(f"{'+' if ahead_500 >= 0 else ''}₹{ind(ahead_500, 0)} vs Nifty 500", bold))
        val_cells.append(P("", center))
        b_rows.append(val_cells)

        b_widths = [52, 27, 20, 32, 32, 32, 32, 32, 20]
        bt = Table(b_rows, colWidths=[w * mm for w in b_widths], repeatRows=1)
        bt.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.35, grey),
            ("BACKGROUND", (0, 0), (-1, 0), navy),
            ("ROWBACKGROUNDS", (0, 1), (-1, -3), [colors.white, soft]),
            ("BACKGROUND", (0, -2), (-1, -1), blue),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
            ("LEFTPADDING", (0, 0), (-1, -1), 2.5), ("RIGHTPADDING", (0, 0), (-1, -1), 2.5),
        ]))
        story += [KeepTogether([
            P(f"3. Benchmark & 4-Index Nifty Comparison Matrix — Portfolio beat {cmp_.get('indices_beaten', 0)} of 4 Nifty Indices", sec_h),
            bt,
            Spacer(1, 2),
            P(cmp_.get("benchmark_note") or "Each purchase is notionally invested in each Nifty index on the exact purchase date.", small),
        ])]

    cut("risk")
    # Section 4: Fund Horizon Quality, Risk, Capture Ratios & Drawdown Matrix
    risk_rows = mat.get("risk_matrix") or []
    if risk_rows:
        r_hdr = [
            P("Scheme", head_l), P("Category", head_l), P("Value (₹)", head),
            P("3Y CAGR", head), P("Up Capture (3Y)", head), P("Down Capture (3Y)", head), P("Capture Ratio", head),
            P("Max Fall (3Y)", head), P("Max Fall (All)", head), P("FH Score", head), P("FH Signal", head), P("Live NAV Date", head),
        ]
        r_tbl_rows = [r_hdr]
        for rm in risk_rows:
            sig = rm.get("fh_signal") or ("Excluded" if rm.get("reason") else "-")
            r_tbl_rows.append([
                P(rm["name"] + (" ★" if rm.get("recommended") else ""), bold),
                P(rm.get("category") or "-"),
                P(ind(rm.get("value"), 0), right),
                P("-" if rm.get("cagr_3y") is None else f"{rm['cagr_3y']:.2f}%", right),
                P("-" if rm.get("cap_up_3y") is None else f"{rm['cap_up_3y']:.0f}%", center),
                P("-" if rm.get("cap_down_3y") is None else f"{rm['cap_down_3y']:.0f}%", center),
                P("-" if rm.get("cap_ratio_3y") is None else f"{rm['cap_ratio_3y']:.2f}", center_b),
                P("-" if rm.get("max_dd_3y") is None else f"{rm['max_dd_3y']:.1f}%", right),
                P("-" if rm.get("max_dd_all") is None else f"{rm['max_dd_all']:.1f}%", right),
                P("-" if rm.get("fh_score") is None else f"{rm['fh_score']:.1f}", center_b),
                P(sig, center_b),
                P(rm.get("nav_date") or "-", center),
            ])
        r_widths = [58, 30, 24, 18, 20, 20, 18, 19, 19, 17, 17, 17]
        rt = Table(r_tbl_rows, colWidths=[w * mm for w in r_widths], repeatRows=1)
        rt.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.35, grey),
            ("BACKGROUND", (0, 0), (-1, 0), navy),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, soft]),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
            ("LEFTPADDING", (0, 0), (-1, -1), 2.5), ("RIGHTPADDING", (0, 0), (-1, -1), 2.5),
        ]))
        story += [P("4. Fund Horizon Quality, Risk, Capture Ratios & Drawdown Matrix", sec_h), rt]

    cut("stress")
    # Section 5: Stress Test Matrix & Portfolio Observations
    stress_rows = mat.get("stress_test") or []
    recs = mat.get("recommendations") or []
    if stress_rows or recs:
        st_hdr = [P("Market Stress Scenario", head_l), P("Covered", head), P("Est. Impact (₹)", head), P("Impact (%)", head)]
        st_data = [st_hdr] + [[P(s["scenario"]), P(s["covered"], center), P(s["change_inr"], right_b), P(s["change_pct"], right_b)] for s in stress_rows]
        st_tbl = Table(st_data, colWidths=[76 * mm, 18 * mm, 24 * mm, 18 * mm], repeatRows=1) if stress_rows else P("")
        if stress_rows:
            st_tbl.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.35, grey), ("BACKGROUND", (0, 0), (-1, 0), navy),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, soft]), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
            ]))
        rec_items = [Paragraph(f"• <b>{xml_escape(rc['title'])}:</b> {xml_escape(rc['body'])}", body) for rc in recs[:4]]
        rec_box = Table([[r] for r in rec_items], colWidths=[136 * mm]) if rec_items else P("")
        if rec_items:
            rec_box.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), soft), ("BOX", (0, 0), (-1, -1), 0.35, grey), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5)]))
        s5 = Table([[st_tbl, P(""), rec_box]], colWidths=[136 * mm, 5 * mm, 136 * mm])
        s5.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        story += [P("5. Stress Test Matrix & Portfolio Observations", sec_h), s5]
        other_v = sum(float(r.get("value") or 0) for r in data.get("rows") or [] if r.get("asset_class") in ("PMS", "Direct Equity"))
        tot_v = sum(float(r.get("value") or 0) for r in data.get("rows") or [])
        if stress_rows and other_v > 0 and tot_v > 0:
            story.append(P(f"Stress rows cover mutual funds only. PMS and direct equity (₹{ind(other_v, 0)}, {other_v / tot_v * 100:.1f}% of the portfolio) have no NAV history here and are not stressed; "
                           "impact percentages are on the mutual-fund value.", small))

    cut("factsheets")
    # Factsheets (PMS / AMC)
    for fs in data.get("factsheets") or []:
        ft = Table([[P(fs["source"], head_l), P("", head)]] + [[P(it["label"], bold), P(it["value"])] for it in fs["items"]], colWidths=[75 * mm, 202 * mm])
        ft.setStyle(TableStyle([("SPAN", (0, 0), (-1, 0)), ("BACKGROUND", (0, 0), (-1, 0), navy), ("GRID", (0, 0), (-1, -1), 0.35, grey), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, soft]), ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]))
        story += [P("Factsheet & Strategy Highlights", sec_h), ft]

    cut("notes")
    # Notes & Regulatory Disclosures
    story += [P("Notes & Regulatory Disclosures:", ParagraphStyle("nt", parent=bold, spaceBefore=6))]
    story += [P(f"{i}. {n}", small) for i, n in enumerate(NOTES, 1)]
    for d_line in DISCLOSURE_LINES[:3]:
        story.append(P(f"• {d_line}", small))

    cut("annex")
    # Annexure: Attached Copies of Uploaded Source Statements (rendered within ReportLab using Google Sans)
    if data.get("attach_statements", True) and on("annex"):
        s_files = data.get("source_files") or []
        seen_ids: set[str] = set()
        annex_idx = 0
        for sf in s_files:
            fid = str(sf.get("id") or "")
            if not fid or fid in seen_ids:
                continue
            seen_ids.add(fid)
            loaded = load_statement_blob(fid)
            if not loaded:
                continue
            sf_name, sf_bytes, sf_pw = loaded
            annex_idx += 1
            story += [
                P(f"Annexure S{annex_idx} — Attached Source Statement Copy: {sf_name}", sec_h),
                P(f"Original uploaded file ({round(len(sf_bytes) / 1024, 1)} KB) · SHA-256: {fid}… · Verified & consolidated into this report.", small),
                Spacer(1, 4),
            ]
            if is_pdf(sf_name, sf_bytes):
                try:
                    jpegs, n_pages = _annex_jpegs(fid, sf_name, sf_bytes, sf_pw)
                except Exception:
                    jpegs, n_pages = [], 0
                if jpegs:
                    for p_no in range(1, len(jpegs) + 1):
                        jpg, pw, ph = jpegs[p_no - 1]
                        scale_f = min(268 * mm / max(pw, 1), 160 * mm / max(ph, 1))
                        img = RLImage(io.BytesIO(jpg), width=pw * scale_f, height=ph * scale_f)
                        story.append(img if p_no == 1 else KeepTogether([P(f"Annexure S{annex_idx} (cont.) — {sf_name} (Page {p_no} of {n_pages})", sec_h), Spacer(1, 3), img]))
                    if n_pages > len(jpegs):
                        story.append(P(f"Only the first {len(jpegs)} of {n_pages} pages of this statement are attached here; the original upload is kept on record (SHA-256 above).", small))
                else:
                    try:
                        raw_t = extract_text(sf_name, sf_bytes)
                    except Exception:
                        raw_t = ""
                    for ln in (raw_t or "PDF statement attached.").splitlines()[:120]:
                        story.append(P(ln, small))
            elif is_image(sf_name, sf_bytes):
                try:
                    from PIL import Image as PILImage

                    with PILImage.open(io.BytesIO(sf_bytes)) as pim:
                        rgb_im = pim.convert("RGB")
                        pw, ph = rgb_im.size
                        img_buf = io.BytesIO()
                        rgb_im.save(img_buf, format="JPEG", quality=88)
                    max_w, max_h = 268 * mm, 160 * mm
                    scale_f = min(max_w / max(pw, 1), max_h / max(ph, 1))
                    story.append(RLImage(io.BytesIO(img_buf.getvalue()), width=pw * scale_f, height=ph * scale_f))
                except Exception:
                    story.append(P(f"Attached image statement: {sf_name}", body))
            else:
                # Spreadsheet / CSV / Word / Text statement copy rendered as a clean table
                from app.backoffice import portfolio_screen

                sheet_rows = portfolio_screen.read_table_rows(sf_name, sf_bytes)
                if sheet_rows and sheet_rows[0]:
                    raw_r = [r for r in sheet_rows[0] if any(c is not None and str(c).strip() for c in r)][:80]
                    max_c = min(max((len(r) for r in raw_r), default=1), 12)
                    t_data = [[P(str(r[c_i] if c_i < len(r) and r[c_i] is not None else ""), head if r_i == 0 else body) for c_i in range(max_c)] for r_i, r in enumerate(raw_r)]
                    if t_data:
                        cw = 275 * mm / max(max_c, 1)
                        st_copy = Table(t_data, colWidths=[cw] * max_c, repeatRows=1)
                        st_copy.setStyle(TableStyle([
                            ("GRID", (0, 0), (-1, -1), 0.35, grey),
                            ("BACKGROUND", (0, 0), (-1, 0), navy),
                            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, soft]),
                            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                            ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                        ]))
                        story.append(st_copy)
                else:
                    try:
                        raw_t = extract_text(sf_name, sf_bytes)
                    except Exception:
                        raw_t = ""
                    line_rows = [[P(ln[:180], body)] for ln in (raw_t or "").splitlines() if ln.strip()][:90]
                    if line_rows:
                        st_copy = Table([[P(f"Statement Transcript — {sf_name}", head_l)]] + line_rows, colWidths=[275 * mm], repeatRows=1)
                        st_copy.setStyle(TableStyle([
                            ("GRID", (0, 0), (-1, -1), 0.3, grey),
                            ("BACKGROUND", (0, 0), (-1, 0), navy),
                            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, soft]),
                            ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                        ]))
                        story.append(st_copy)

    cut("transactions")
    if on("transactions"):
        story += transactions_block()
    cut("")
    for k in order:
        story += chunks.get(k, [])

    def decorate_page(cv, doc):
        cv.saveState()
        cv.setStrokeColor(teal)
        cv.setLineWidth(0.6)
        cv.line(10 * mm, 9.5 * mm, landscape(A4)[0] - 10 * mm, 9.5 * mm)
        cv.setFont(BODY_FONT, 6.8)
        cv.setFillColor(muted)
        cv.drawString(10 * mm, 6 * mm, f"{FIRM} ({ARN})  ·  Confidential Consolidated Client Report  ·  Generated {gen_at}".replace("<", "‹"))
        cv.drawRightString(landscape(A4)[0] - 10 * mm, 6 * mm, f"{c.get('name') or 'Client'}  |  As on {val_date_str}  |  Page {doc.page}".replace("<", "‹"))
        cv.restoreState()

    lm, rm, tm, bm = (mg.get(k, d) * mm for k, d in (("left", 10), ("right", 10), ("top", 10), ("bottom", 13)))
    avail = landscape(A4)[0] - lm - rm

    def fit(items: list[Any]) -> None:  # shrink tables that no longer fit between the chosen margins
        for f in items:
            if isinstance(f, KeepTogether):
                fit(f._content)
            elif isinstance(f, Table) and getattr(f, "_colWidths", None) and sum(f._colWidths) > avail:
                k = avail / sum(f._colWidths)
                f._colWidths = [w * k for w in f._colWidths]
    fit(story)

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=lm, rightMargin=rm, topMargin=tm, bottomMargin=bm,
                      title=f"Portfolio Valuation Report - {c.get('name') or 'Client'}", author=FIRM).build(story, onFirstPage=decorate_page, onLaterPages=decorate_page)
    return buf.getvalue()

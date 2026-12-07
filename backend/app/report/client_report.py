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

from app.backoffice.analytics.pms_math import DAY_COUNT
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


ANNEX_MAX_PAGES = 60  # a source statement longer than this is cited by SHA-256, not embedded
MONEY_TOL = 0.01  # rupees: a gate fails above this
XIRR_WARN_PP = 0.05  # provider-vs-recomputed XIRR variance that is reported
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


def _scheme_page_map(pages: list[str], pattern: re.Pattern) -> dict[str, int]:
    """First page (1-based) on which each scheme header appears. ``pattern``
    must carry the scheme name in its ``name`` group. Used so gates can cite
    file, page and row; an empty page list means no page is known."""
    out: dict[str, int] = {}
    for i, pg in enumerate(pages or [], 1):
        for ln in pg.splitlines():
            if m := pattern.search(ln):
                out.setdefault(m.group("name").strip(), i)
    return out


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
    xr = re.search(r"XIRR-Since Beginning\s*:?\s*(-?\d+\.\d+)\s*%", flat)  # colon form as printed ("XIRR-Since Beginning: 13.22%")
    rows: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    for ln in text.splitlines():
        ln = re.sub(r"\s+", " ", ln).strip()
        if m := _CW_HDR.match(ln):
            cur = {"name": m.group("name").strip(), "isin": m.group("isin"), "folio": m.group("folio").strip(), "nav_date": ing.parse_date(re.sub(r" (\d{2})$", r" 20\1", m.group("nav"))) or "", "tx": [], "cagr": 0.0, "total_amount": None}
            rows.append(cur)
        elif cur is not None and (m := _CW_ROW.match(ln)):
            v = [_num(x) for x in m.group(3).split()]
            cur["tx"].append({"date": ing.parse_date(m.group(1)), "pur": v[0], "div_reinv": v[1], "units": v[3], "cnav": v[4], "val": v[5], "div_pay": v[6], "days": int(v[7])})
        elif cur is not None and (m := _CW_TOT.match(ln)):
            cur["cagr"] = _num(m.group(1).split()[-1])
            cur["total_amount"] = _num(m.group(1).split()[0])  # Total line, first figure: the scheme's purchase-amount total (gate G4c input)
    if any(t["div_reinv"] or t["div_pay"] for r in rows for t in r["tx"]):  # methodology step 1: no agreed treatment yet, so stop
        raise ValueError("A Prudent lot carries a dividend; the treatment of dividends on units-held lots has not been agreed, so the statement is not used.")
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
            "xirr": float(xr.group(1)) if xr else None, "reported_invested": amt("Invested Amount"), "reported_value": amt("Current Amount"),
            "scheme_totals": [{"name": r["name"], "folio": r["folio"], "total_amount": r.get("total_amount")} for r in rows if any(t["date"] for t in r["tx"])]}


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


def _fy_gross_new_investments(data: dict[str, Any]) -> None:
    """FY "new investments" means gross purchases (methodology step 10), not
    net flows. Relabel each covered year's "new" to its "bought" figure and
    keep the net figure apart as "new_net"; "cum_new" becomes cumulative
    gross. The table's "net_new" total stays net investment: it is left as
    fy_matrix computed it, and only filled from the kept net figures when
    it was missing."""
    fy = (data.get("matrices") or {}).get("fy") or {}
    years = fy.get("years") or []
    cum: float | None = 0.0
    for y in years:
        if y.get("bought") is None:
            cum = None
            y["cum_new"] = None
            continue
        y["new_net"] = y.get("new")
        y["new"] = y["bought"]
        cum = None if cum is None else round(cum + float(y["bought"]), 2)
        y["cum_new"] = cum
    if fy.get("net_new") is None:
        nets = [y.get("new_net") for y in years if y.get("new_net") is not None]
        if nets and len(nets) == len(years):
            fy["net_new"] = round(sum(nets), 2)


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

        if str(r.get("isin") or "").upper().startswith("INE") and r.get("asset_class") != "PMS":  # INE = a company's shares; mutual funds are INF
            r["asset_class"], r["category"], r["code"] = "Direct Equity", "Direct Equity", None  # never matched to an AMFI scheme code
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

        # Bug 4 fix: a PMS line that only states a start date and a contribution
        # is NOT one dated contribution. No flow is invented; the row keeps the
        # provider's own figure (see the PMS branch below).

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
            # the published XIRR is always recomputed from dated cash flows (ACT/365, terminal +value on the valuation date);
            # the provider's figure is kept only as provider_xirr for the variance warning. Flows on the valuation date
            # itself are included: their units are in the terminal value, so dropping them would count that money as free gain.
            if r.get("ann_ret") and "provider_xirr" not in r:
                r["provider_xirr"] = r["ann_ret"]
            if (r.get("asset_class") != "PMS" or not r.get("ann_ret")) and span_d >= 365 and val > 0:  # PMS: the provider IRR stands only when no dated flows can reproduce one
                res_x = calculate_xirr([(d, -a) for d, a in raw_fl if d <= val_iso], terminal_value=val, terminal_date=val_iso)
                if res_x.get("xirr") is not None:
                    r["ann_ret"] = round(res_x["xirr"] * 100, 2)
                    pv = r.get("provider_xirr")
                    if pv and abs(r["ann_ret"] - pv) > (0.02 if r.get("basis") == "units_held" else XIRR_WARN_PP):  # Prudent lots reproduce the printed XIRR to 0.02pp
                        data.setdefault("warnings", []).append(f"{r.get('name')} ({r.get('folio')}): provider XIRR {pv:.2f}% differs from {r['ann_ret']:.2f}% recomputed from its dated cash flows; the recomputed figure is published.")
            if not r.get("ann_ret"):
                r["ann_ret"] = r["abs_ret"]
            # shortcut: PMS contribution dates are unknown; for the portfolio XIRR use the single day-one amount that reproduces the
            # provider's own IRR (a lump of the full contribution understates it). Upgrade when a dated PMS ledger is uploaded.
            for d, a in raw_fl:
                if r.get("asset_class") != "PMS":  # PMS is never pooled with mutual funds in one XIRR (it keeps its own provider figure)
                    all_dated_flows.append((d, -a))
                if earliest_date is None or d < earliest_date:
                    earliest_date = d
            if val > 0 and r.get("asset_class") != "PMS":
                all_dated_flows.append((val_iso, val))  # one terminal date for every holding
        else:
            # Derive timeframe & synthetic flow from from_date, days, or XIRR / NAV history
            f_iso = _iso_date(r.get("from_date"))
            if not f_iso and r.get("days") and int(r["days"]) > 0:
                f_iso = (val_d - timedelta(days=int(r["days"]))).isoformat()
                r["from_date"] = f_iso
            dated_start = bool(f_iso)  # a date the statement gave (or days it gave) is real; a solved date was a guess and is no longer made (bug 3)
            if not f_iso and r.get("asset_class") != "PMS":
                # Bug 3 fix: no dated transactions and no statement-given start
                # means the return is N/A, not a solved purchase date. The
                # holding is left out of the portfolio XIRR below.
                r["ann_ret"] = None
                r["needs"] = "transaction dates"
                msg = (f"{r.get('name')} ({r.get('folio')}): no transaction dates, so its return is N/A; "
                       "upload its transaction-wise statement to include it.")
                if msg not in data.setdefault("warnings", []):
                    data["warnings"].append(msg)
            if f_iso:
                try:
                    fd_obj = date.fromisoformat(f_iso[:10])
                    span_d = max((val_d - fd_obj).days, 1)
                    r["days"] = r.get("days") or span_d
                    if not r.get("ann_ret") and inv > 0 and val > 0 and r.get("asset_class") != "PMS":
                        if span_d >= 365:
                            cagr_v = (math.pow(val / inv, DAY_COUNT / span_d) - 1.0) * 100
                            r["ann_ret"] = round(cagr_v, 2)
                        else:
                            r["ann_ret"] = r["abs_ret"]
                            r["flag"] = r.get("flag") or "†"
                    if inv > 0 and val > 0 and fd_obj < val_d:
                        # only a statement-given start date enters the portfolio XIRR, as one purchase of the amount invested
                        if dated_start and r.get("asset_class") != "PMS":
                            all_dated_flows.append((fd_obj.isoformat(), -inv))
                            all_dated_flows.append((val_iso, val))
                        if earliest_date is None or fd_obj.isoformat() < earliest_date:
                            earliest_date = fd_obj.isoformat()
                except ValueError:
                    pass

        r["ann_ret"] = None if r.get("ann_ret") is None else max(-100.0, min(1e5, float(r["ann_ret"])))  # the API rejects anything outside this range; None stays N/A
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
        msg = (f"Portfolio XIRR covers only the {dated_rows} holdings with dated transactions; {no_flow_rows} holdings have none, so they are left out rather than "
               "given a guessed purchase date. Upload their transaction-wise statements to include them.")
        if msg not in data.setdefault("warnings", []):
            data["warnings"].append(msg)
    if any(r.get("asset_class") == "PMS" for r in rows):
        data["xirr_scope"] = "excluding PMS"  # boss rule: no XIRR for MF and PMS combined
        data["xirr"] = None if len(all_dated_flows) < 2 else data.get("xirr")
    if len(all_dated_flows) >= 2:
        rx = calculate_xirr(all_dated_flows)
        if rx.get("xirr") is not None:
            if data.get("xirr") is not None:
                data["provider_xirr"] = data["xirr"]
            data["xirr"] = round(rx["xirr"] * 100, 2)
    # no value-weighted average of holding XIRRs: it is not a portfolio XIRR (xirr stays None, shown as a dash)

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

    live_nav = _iso_date((fh_analysis or {}).get("nav_date"))
    if live_nav and live_nav < (earliest_date or ""):  # predates the relationship = wrong field (25-Apr-2017): G5 blocks the PDF
        data["live_nav_rejected"] = {"date": live_nav, "from": earliest_date}
        live_nav = None
    elif live_nav and live_nav > val_iso:  # live metrics newer than the statement are normal; printed with their own date beside the valuation date
        data.setdefault("warnings", []).append(f"Risk metrics use live NAV dated {_fmt_date(live_nav)}, after the valuation date {_fmt_date(val_iso)}.")
    data["matrices"] = {
        "timeframe": {
            "inception_date": client.get("inception") or (_fmt_date(earliest_date) if earliest_date else ""),
            "valuation_date": client.get("date") or _fmt_date(latest_date),
            "generated_at": datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y, %H:%M IST"),
            "span_days": timeframe_days,
            "span_short": _dur(date.fromisoformat(earliest_date), val_d, True) if timeframe_days else "",
            "summary": client.get("timeframe") or "",
            "live_nav_date": live_nav,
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
        _fy_gross_new_investments(data)  # FY "new investments" means gross purchases (step 10), not net flows
    except Exception as e:
        data["matrices"]["fy"] = None
        w = f"Financial-year summary not computed ({type(e).__name__}: {e}); the FY section is omitted."
        if w not in data.setdefault("warnings", []):
            data["warnings"].append(w)
    return data


# ProAffluence MF Transaction Report: a dated transaction line, counted loosely
# (serial, type words, DD-MM-YYYY date, rupee amount) so a line the strict
# parser regex drops still counts. Same pattern as the FundsIndia ledger check
# in app.report.fi_ledger (loose dated-line count vs parsed rows).
_PA_TXN_LINE = re.compile(r"^\s*\d+\s+[A-Za-z][A-Za-z ./-]*?\d{1,2}-\d{1,2}-\d{4}\s+₹")


# Engine kinds that are a valuation or summary only (no dated flows by
# construction): a row from one of these only cross-checks a holding another
# file reports in full, so merging it into the transaction row is enrichment,
# not a duplicate. Every other kind is a transaction source (or unknown, which
# fails closed as one): the same folio+scheme on two of those is the same
# money twice and must survive to the belonging check.
_CROSSCHECK_KINDS = ("folio_wise", "mf_summary")


def _proaffluence_parsed_rows(holdings: list[dict[str, Any]]) -> int:
    """Dated transaction lines the ProAffluence parse can account for.

    Each dated line yields at most one cash flow and at most one unit lot on
    its own date, so per holding and date the number of lines accounted for is
    the larger of the two counts. A line that yields neither (no cash and no
    unit change, e.g. a pledge row) is not accounted for and is reported by the
    caller as unparsed rather than silently dropped.
    """
    total = 0
    for h in holdings:
        per_date: dict[str, list[int]] = {}
        for d, _a in h.get("flows") or []:
            per_date.setdefault(d, [0, 0])[0] += 1
        for d, _u in h.get("lots") or []:
            per_date.setdefault(d, [0, 0])[1] += 1
        total += sum(max(flows_n, lots_n) for flows_n, lots_n in per_date.values())
    return total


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
        cw_pages = _scheme_page_map(pages_plain, _CW_HDR)
        for r_ in res["rows"]:
            r_["basis"] = "units_held"
            r_["source_file"] = name
            if cw_pages.get(r_["name"]):
                r_["source_page"] = cw_pages[r_["name"]]
        # Step 4 record for the gates: per-scheme lot totals vs the printed Total
        # line (amount only: the other Total-line columns are not mapped), grand
        # lots vs the family summary, and the printed XIRR (our XIRR is computed
        # by the gate caller from these rows).
        by_scheme = {(s["name"], s["folio"]): s for s in cw.get("scheme_totals") or []}
        schemes_rec = []
        for r_ in res["rows"]:
            st = by_scheme.get((r_["name"], r_["folio"])) or {}
            schemes_rec.append({"scheme": r_["name"], "folio": r_["folio"], "page": cw_pages.get(r_["name"]),
                                "lots": {"amount": float(r_["invested"]), "units": float(r_["units"]), "value": float(r_["value"])},
                                "printed": {"amount": st.get("total_amount"), "units": None, "value": None}})
        res["reconciliation"] = {"file": name, "kind": "prudent", "prudent": {
            "schemes": schemes_rec,
            "grand_lots": {"amount": round(sum(r_["invested"] for r_ in res["rows"]), 2),
                           "units": round(sum(r_["units"] for r_ in res["rows"]), 4),
                           "value": round(sum(r_["value"] for r_ in res["rows"]), 2)},
            "grand_printed": {"amount": cw.get("reported_invested"), "units": None, "value": cw.get("reported_value")},
            "printed_xirr": cw.get("xirr"), "computed_xirr": None}}
        if (heads := full_plain.count(" # ISIN:")) > len(cw["rows"]):
            res["warnings"].append(f"{name}: {heads} scheme headers found but {len(cw['rows'])} read; check the statement before sending the report.")
        if cw["reported_invested"] is not None and cw["reported_value"] is not None:
            res["reported_invested"], res["reported_value"] = cw["reported_invested"], cw["reported_value"]
        return res

    # 0b. FundsIndia full transaction ledger (every investor, every dated row; redeemed schemes included)
    from app.report import fi_ledger

    if fi_ledger.is_ledger(full_plain):
        layout_text = "\n".join(pages_layout) or full_plain
        hs = fi_ledger.parse(layout_text)  # the column layout, not the plain text: plain splits each row's cells apart
        res["kind"] = "fundsindia_ledger"
        res["client"]["date"] = _fmt_date(max((h["nav_date"] for h in hs), default=""))
        members: dict[str, float] = {}
        for h in hs:
            members[h["member"]] = members.get(h["member"], 0.0) + h["value"]
        # the report is titled with the largest investor by value, not the first section in the file
        res["client"]["name"] = max(members, key=members.get) if members else ""
        if len(members) > 1:
            largest = max(members, key=members.get)
            res["warnings"].append(
                "This statement covers more than one investor ("
                + ", ".join(f"{m}: ₹{v:,.2f}" for m, v in sorted(members.items(), key=lambda kv: -kv[1]))
                + f"); the report is titled with the largest investor ({largest}) and holds all of them. Split it per investor before sending.")
        # Step 4 record for the gates (fi_ledger.parse already raises on a unit
        # break, a FIFO-gain or switch mismatch, so a record here means it tied).
        fi_pages = _scheme_page_map(pages_layout, re.compile(r"Scheme Name\s*:\s*(?P<name>.+?)\s{2,}NAV as on"))
        res["reconciliation"] = {"file": name, "kind": "fundsindia_ledger",
                                 "dated_lines": sum(1 for ln in layout_text.splitlines() if re.match(r"^\s*\d\d/\d\d/\d{4}\s", ln)),
                                 "parsed_rows": sum(len(h["flows"]) for h in hs)}
        for h in hs:
            inv = round(sum(a for _d, a in h["flows"]), 2)  # net investment: money in less money out (methodology step 10)
            if any(a < 0 for _d, a in h["flows"]) and h.get("fifo_cost") is not None:
                # money left this holding (redemption / switch out): invested is the cost of the units still held,
                # not net cash. Net cash counts gains already switched out as if they were still in this fund.
                inv = round(float(h["fifo_cost"]), 2)
            row = _make_row(
                name=h["scheme"], folio=h["folio"] or "-", invested=inv, units=h["units"], nav=h["nav"], value=h["value"],
                flows=h["flows"], lots=h["lots"], nav_date=h["nav_date"], source_file=name,
                from_date=min((d for d, a in h["flows"] if a > 0), default=""), to_date=max((d for d, a in h["flows"] if a > 0), default=""),
                inst=str(sum(a > 0 for _d, a in h["flows"])),
            ) | {"investor": h["member"]}
            if fi_pages.get(h["scheme"]):
                row["source_page"] = fi_pages[h["scheme"]]
            res["rows"].append(row)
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
    txn_pages = pages_layout or [text]
    txn = pr_api._parse_mf_txn_report(txn_pages)
    if txn is None and pages_pdfium:
        txn = pr_api._parse_mf_txn_report(pages_pdfium)
        if txn is not None:
            txn_pages = pages_pdfium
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
        blocks = len(re.findall(r"Avg NAV:", "\n".join(txn_pages)))
        if blocks > len(txn["holdings"]):  # a scheme block the reader could not parse must never vanish silently
            res["warnings"].append(f"{name}: {blocks} scheme blocks found but {len(txn['holdings'])} read; check the statement before sending the report.")
        # Step 4 record for the gates: opening balances per scheme, as printed.
        # The parser already raises on a non-zero opening, so a record here means
        # they tied; the gate re-verifies from this record.
        _txn_pages = pages_layout or [text]
        openings: list[dict[str, Any]] = []
        _cur_scheme: str | None = None
        for _pi, _pg in enumerate(_txn_pages, 1):
            for _ln in _pg.splitlines():
                if _m := pr_api._TX_SCHEME.match(_ln):
                    _cur_scheme = _m["name"].strip()
                elif _m := pr_api._TX_OPEN.match(_ln):
                    openings.append({"scheme": _cur_scheme or "", "units": ing.to_num(_m["units"]) or 0.0,
                                     "page": _pi if pages_layout else None})
        res["reconciliation"] = {"file": name, "kind": "proaffluence_ledger", "opening_balances": openings}
        # Methodology step 4 check 1: dated lines equal parsed rows. The count
        # is independent of the parser (loose line pattern vs its strict row
        # regex), so a dated line in an unexpected shape is reported, not lost.
        res["dated_lines"] = sum(1 for ln in "\n".join(txn_pages).splitlines() if _PA_TXN_LINE.match(ln))
        res["parsed_txn_rows"] = _proaffluence_parsed_rows(txn["holdings"])
        if res["dated_lines"] != res["parsed_txn_rows"]:
            res["warnings"].append(f"{name}: {res['dated_lines']} dated transaction lines found but {res['parsed_txn_rows']} parsed; check the statement before sending the report.")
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

    # 4b. PMS manager's strategy factsheet (TWRR table, no client account): a factsheet page, never a holding row
    if fs := statements.parse_pms_strategy_factsheet(text):
        res["factsheets"].append(fs["factsheet"])
        res["warnings"].append(f"{name}: strategy-level factsheet (returns are TWRR of the strategy, not this client's XIRR). It has no contribution, holdings value or client account, so it is shown as a factsheet only.")
        res["kind"] = "pms_factsheet"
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
        "reconciliation": [],  # step 4 records, one per parsed file; check_gates blocks on any failure
        "source_files": [],
        "duplicate_holdings": [],  # same folio+scheme on two files, kept as two rows for the belonging check (never merged)
        "attach_statements": True,
        "dashboard": None,
    }
    names_by_file: dict[str, str] = {}
    dates_by_file: dict[str, str] = {}
    # Where each kept row came from: id(row) -> (SHA-256 of its file bytes,
    # engine kind of its file). The row dicts themselves carry no origin, so
    # the merge below can tell a true re-upload (same bytes) from two files
    # reporting the same holding. Rows stay in out["rows"] for the whole run,
    # so id() stays valid here.
    row_origin: dict[int, tuple[str, str]] = {}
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
        if r.get("reconciliation"):  # step 4 record for the gates, with this file's name on it
            rec = dict(r["reconciliation"])
            rec.setdefault("file", name)
            out["reconciliation"].append(rec)
        cur_sha = hashlib.sha256(data).hexdigest()  # same bytes = the same file, however it is named
        cur_kind = r.get("kind") or ""
        names_by_file[name] = (r.get("client") or {}).get("name") or ""
        dates_by_file[name] = (r.get("client") or {}).get("date") or ""
        for k, v in (r.get("client") or {}).items():
            if v and not out["client"].get(k):
                out["client"][k] = v
        if r.get("xirr") is not None and out["xirr"] is None:
            out["xirr"] = float(r["xirr"])
        if r.get("reported_invested") is not None:  # banner vs its own rows, per source file, so one wrong banner cannot hide behind another
            d_inv = round(float(r["reported_invested"]) - sum(x["invested"] for x in r.get("rows") or []), 2)
            d_val = round(float(r["reported_value"]) - sum(x["value"] for x in r.get("rows") or []), 2)
            if abs(d_inv) > MONEY_TOL or abs(d_val) > MONEY_TOL:
                out["warnings"].append(f"{name}: the provider's headline differs from the sum of its own rows by invested ₹{d_inv:,.2f} and value ₹{d_val:,.2f}; the report uses the rows.")
        if r.get("dashboard") and (not out["dashboard"] or not out["dashboard"].get("table")):
            out["dashboard"] = r["dashboard"]
            if r["dashboard"].get("since", {}).get("portfolio") is not None and out["xirr"] is None:
                out["xirr"] = float(r["dashboard"]["since"]["portfolio"])
        if r.get("rows"):
            # Deduplicate / enrich when both a summary report and a transaction report for the same folio+scheme are uploaded.
            # Anything else with the same folio+scheme on two files is the same
            # money twice: both rows are kept so the API-layer belonging check
            # sees the duplicate (merging here used to drop the second file's
            # flows and hide it). Only a true re-upload (same file bytes), a
            # valuation/summary cross-check, or a PMS as-on-date resolution
            # still merges into one row.
            for new_row in r["rows"]:
                new_row["source_file"] = new_row.get("source_file") or name
                new_row.setdefault("investor", names_by_file.get(name, ""))
                dup = next(
                    (ex for ex in out["rows"]
                     if ex.get("folio") not in (None, "", "-") and ex.get("folio") == new_row.get("folio")
                     and (ex.get("name", "").lower()[:20] == new_row.get("name", "").lower()[:20] or (ex.get("isin") and ex.get("isin") == new_row.get("isin")))),
                    None,
                )
                if dup is not None:
                    dup_sha, dup_kind = row_origin.get(id(dup), ("", ""))
                    same_file = bool(cur_sha) and dup_sha == cur_sha
                    crosscheck = dup_kind in _CROSSCHECK_KINDS or cur_kind in _CROSSCHECK_KINDS
                    # G17, unchanged: the same scheme, folio and NAV date with
                    # different values is a data conflict, and the merge path
                    # below reports it as a G17 warning that blocks the PDF.
                    # It still merges (the run stops), so it is not a silent
                    # duplicate; every other cross-file duplicate keeps both
                    # rows for the belonging check.
                    nd_a, nd_b = _iso_date(dup.get("nav_date")), _iso_date(new_row.get("nav_date"))
                    value_clash = (new_row.get("asset_class") != "PMS" and nd_a and nd_a == nd_b and dup.get("value") and new_row.get("value")
                                   and abs(float(dup["value"]) - float(new_row["value"])) > 1)
                    if not same_file and not crosscheck and not value_clash and new_row.get("asset_class") != "PMS" and dup.get("asset_class") != "PMS":
                        out["duplicate_holdings"].append({
                            "folio": new_row.get("folio"), "scheme": new_row.get("name"),
                            "files": [dup.get("source_file") or "", name]})
                        out["warnings"].append(
                            f"{name}: {new_row.get('name')} (folio {new_row.get('folio')}) is also reported in "
                            f"{dup.get('source_file') or 'an earlier file'}; the same holding appears in two files, "
                            "so both rows are kept for the belonging check. Remove one file or correct the source.")
                        out["rows"].append(new_row)
                        row_origin[id(new_row)] = (cur_sha, cur_kind)
                        continue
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
                            row_origin[id(dup)] = (cur_sha, cur_kind)  # the row is now the later file's
                            continue
                        out["warnings"].append(msg + ("The earlier statement is kept because it is not older." if d_old and d_new else "The first file is kept because the as-on dates cannot be compared; remove one file or fix its date."))
                    if (new_row.get("asset_class") != "PMS" and nd_a and nd_a == nd_b and dup.get("value") and new_row.get("value")
                            and abs(float(dup["value"]) - float(new_row["value"])) > 1):  # same scheme, folio and NAV date, different value: two sources disagree
                        out["warnings"].append(f"G17: {new_row.get('name')} ({new_row.get('folio')}) is in {dup.get('source_file') or 'an earlier file'} and {name} on {nd_a} with values "
                                               f"{dup['value']:,.2f} and {new_row['value']:,.2f}; remove one file or correct the source.")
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
                    row_origin[id(new_row)] = (cur_sha, cur_kind)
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
        if r.get("dated_lines") is not None:  # ProAffluence: independent dated-line count vs parsed rows (step 4 check 1)
            rec_meta["dated_lines"] = r["dated_lines"]
            rec_meta["parsed_txn_rows"] = r.get("parsed_txn_rows")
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
        # title with the largest investor by value in the report, not the first file's client
        tot: dict[str, float] = {}
        for r in out["rows"]:
            inv_name = r.get("investor") or names_by_file.get(r.get("source_file") or "", "")
            if inv_name:
                tot[inv_name] = tot.get(inv_name, 0.0) + float(r.get("value") or 0)
        if tot:
            largest = max(tot, key=tot.get)
            out["client"]["name"] = largest
            out["warnings"].append(f"Statements belong to different investors ({', '.join(sorted(names))}); the report is titled with the largest investor ({largest}) and holds all of them.")
        else:
            out["warnings"].append(f"Statements belong to different investors ({', '.join(sorted(names))}); the report is titled with the first and holds all of them.")
    if len({r.get("source_file") for r in out["rows"]}) > 1:
        out["xirr"] = None  # a statement's own XIRR covers only its holdings: recompute across every uploaded file
    summarize(out)
    enrich_and_compute_matrices(out)
    out["warnings"] = list(dict.fromkeys(out["warnings"]))
    return out


# ---------- totals + PDF ----------

def summarize(data: dict[str, Any]) -> dict[str, Any]:
    """Recompute gain, weights and absolute returns from the (possibly edited) rows."""
    rows = data.get("rows", [])
    inv, val = sum(r["invested"] for r in rows), sum(r["value"] for r in rows)
    inv_rows_val = val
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
    if len(pages) > ANNEX_MAX_PAGES:  # all pages or none: a partial embed fails provenance (the caller prints the file's full SHA-256 instead)
        return (), len(pages)
    for pim in pages:
        buf = io.BytesIO()
        pim.convert("RGB").save(buf, format="JPEG", quality=86)
        out.append((buf.getvalue(), *pim.size))
    return tuple(out), len(pages)


SECTION_KEYS = ("kpi", "summary", "pms", "holdings", "fy", "alloc", "charts", "benchmark", "heatmap", "cashflow", "risk", "stress", "exited", "factsheets", "notes", "transactions", "annex")
DEFAULT_SECTIONS = tuple(k for k in SECTION_KEYS if k != "transactions")  # the transaction report is long: opt-in


def build_client_report(data: dict[str, Any]) -> bytes:
    """The downloadable report: drawn to the Figma "Report design" by app.report.design_pdf. data["sections"] = the keys to
    print, in print order (None = the methodology step 10 order, XIRR_SECTION_ORDER)."""
    from app.report.design_pdf import XIRR_SECTION_ORDER, build

    if "matrices" not in data:
        enrich_and_compute_matrices(data)
    summarize(data)
    from app.report.gates import GateFailure, check_gates

    if failures := check_gates(data):  # a failed gate never becomes a footnote: no PDF
        raise GateFailure(failures)
    order = [k for k in dict.fromkeys(data["sections"] if data.get("sections") is not None else XIRR_SECTION_ORDER) if k in SECTION_KEYS]
    return build(data, order)

from __future__ import annotations
"""Backoffice repository for persistence, querying, and auditing."""

import json
import logging
import sqlite3
import time
import uuid
from collections.abc import Collection
from datetime import UTC, datetime, timedelta
from typing import Any

from app.backoffice.db import ensure_backoffice_schema
from app.backoffice.providers.amfi_ter import base_key as mf_base_key
from app.db import sqlite as _sqlite

logger = logging.getLogger(__name__)

_LIVE_TABLES_SQL = """
CREATE TABLE IF NOT EXISTS factsheets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_key TEXT NOT NULL,
    period TEXT NOT NULL,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    size_bytes INTEGER,
    sha256 TEXT,
    archived_path TEXT,
    first_seen_at TEXT NOT NULL,
    verified_at TEXT NOT NULL,
    UNIQUE (source_key, period)
);
CREATE INDEX IF NOT EXISTS ix_factsheets_source ON factsheets(source_key, period DESC);
CREATE TABLE IF NOT EXISTS mf_schemes (
    scheme_code TEXT PRIMARY KEY,
    scheme_name TEXT NOT NULL,
    amc TEXT,
    category TEXT,
    plan TEXT,
    scheme_option TEXT,
    isin TEXT,
    isin_reinvest TEXT,
    latest_nav REAL,
    nav_date TEXT,
    base_key TEXT,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_mf_schemes_name ON mf_schemes(scheme_name);
CREATE INDEX IF NOT EXISTS ix_mf_schemes_plan ON mf_schemes(plan);
CREATE INDEX IF NOT EXISTS ix_mf_schemes_amc ON mf_schemes(amc);
CREATE INDEX IF NOT EXISTS ix_mf_schemes_category ON mf_schemes(category);
CREATE INDEX IF NOT EXISTS ix_mf_schemes_nav_date ON mf_schemes(nav_date);
CREATE TABLE IF NOT EXISTS mf_ter (
    base_key TEXT PRIMARY KEY,
    scheme_name TEXT NOT NULL,
    regular_ter_pct REAL,
    direct_ter_pct REAL,
    as_of TEXT,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pms_providers (
    apmi_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pms_apmi_strategies (
    provider TEXT NOT NULL,
    strategy_name TEXT NOT NULL,
    strategy_type TEXT NOT NULL,
    service_type TEXT NOT NULL,
    as_on TEXT NOT NULL,
    ia_id TEXT,
    aum_crore REAL,
    return_1m REAL, return_3m REAL, return_6m REAL, return_9m REAL, return_1y REAL,
    return_2y REAL, return_3y REAL, return_4y REAL, return_5y REAL, return_since_inception REAL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (provider, strategy_name, strategy_type, service_type, as_on)
);
CREATE INDEX IF NOT EXISTS ix_pms_apmi_as_on ON pms_apmi_strategies(as_on);
CREATE TABLE IF NOT EXISTS pms_apmi_benchmarks (
    as_on TEXT NOT NULL,
    name TEXT NOT NULL,
    data TEXT NOT NULL,
    PRIMARY KEY (as_on, name)
);
CREATE TABLE IF NOT EXISTS pms_strategy_details (
    ia_id TEXT PRIMARY KEY,
    detail_json TEXT NOT NULL,
    fetched_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS news_items (
    id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL,
    source_name TEXT NOT NULL,
    category TEXT NOT NULL,
    title TEXT NOT NULL,
    link TEXT NOT NULL,
    summary TEXT,
    published_at TEXT,
    fetched_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_news_published ON news_items(published_at);
CREATE TABLE IF NOT EXISTS mf_managers (
    scheme_code TEXT PRIMARY KEY,
    manager_name TEXT NOT NULL,
    manager_start TEXT,
    source TEXT NOT NULL,
    provenance TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS mf_quartile_external (
    scheme_code TEXT,
    window_years INTEGER,
    as_of TEXT,
    quartile INTEGER,
    source TEXT,
    source_url TEXT,
    fetched_at TEXT,
    PRIMARY KEY (scheme_code, window_years, as_of)
);
CREATE TABLE IF NOT EXISTS mf_benchmark_nav (
    instrument_id TEXT,
    date TEXT,
    nav REAL,
    provenance TEXT,
    PRIMARY KEY (instrument_id, date)
);
CREATE TABLE IF NOT EXISTS mf_screening_metrics (
    scheme_code TEXT PRIMARY KEY,
    as_of TEXT NOT NULL,
    cat TEXT NOT NULL,
    amc TEXT,
    scheme_name TEXT NOT NULL,
    manager_name TEXT,
    manager_tenure_years REAL,
    tenure_ratio REAL,
    alpha REAL,
    beta REAL,
    std_dev REAL,
    r_squared REAL,
    information_ratio REAL,
    tracking_error REAL,
    treynor REAL,
    sharpe REAL,
    sortino REAL,
    up_capture REAL,
    down_capture REAL,
    max_drawdown REAL,
    expense_ratio REAL,
    ret_1y REAL,
    cagr_3y REAL,
    cagr_5y REAL,
    cagr_si REAL,
    bench_1y REAL,
    bench_3y REAL,
    bench_5y REAL,
    bench_si REAL,
    cat_avg_1y REAL,
    cat_avg_3y REAL,
    cat_avg_5y REAL,
    cat_avg_si REAL,
    quartile_2y INTEGER,
    quartile_source TEXT,
    rf_source TEXT,
    benchmark_source TEXT,
    history_years REAL,
    quality_flags TEXT,
    provenance_json TEXT
);
CREATE INDEX IF NOT EXISTS ix_mf_screening_cat ON mf_screening_metrics(cat);
CREATE INDEX IF NOT EXISTS ix_mf_screening_amc ON mf_screening_metrics(amc);
CREATE TABLE IF NOT EXISTS screening_presets (
    id TEXT PRIMARY KEY,
    staff_id TEXT NOT NULL,
    name TEXT NOT NULL,
    filters_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_screening_presets_staff ON screening_presets(staff_id);
CREATE TABLE IF NOT EXISTS screening_runs (
    id TEXT PRIMARY KEY,
    staff_id TEXT NOT NULL,
    preset_id TEXT,
    filters_json TEXT NOT NULL,
    stage_counts_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_screening_runs_staff ON screening_runs(staff_id);
CREATE TABLE IF NOT EXISTS briefings (
    brief_date TEXT PRIMARY KEY,
    generated_at TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    payload_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_briefings_date ON briefings(brief_date DESC);
CREATE TABLE IF NOT EXISTS mf_research_shortlist (
    id TEXT PRIMARY KEY,
    staff_id TEXT NOT NULL,
    scheme_code TEXT NOT NULL,
    reason TEXT,
    status TEXT NOT NULL DEFAULT 'active',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (staff_id, scheme_code)
);
CREATE INDEX IF NOT EXISTS ix_mf_research_shortlist_staff ON mf_research_shortlist(staff_id, status);
CREATE TABLE IF NOT EXISTS mf_research_watchlists (
    id TEXT PRIMARY KEY,
    staff_id TEXT NOT NULL,
    name TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (staff_id, name)
);
CREATE TABLE IF NOT EXISTS mf_research_watchlist_items (
    watchlist_id TEXT NOT NULL REFERENCES mf_research_watchlists(id) ON DELETE CASCADE,
    scheme_code TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (watchlist_id, scheme_code)
);
CREATE TABLE IF NOT EXISTS equity_baskets (
    id TEXT PRIMARY KEY,
    staff_id TEXT NOT NULL,
    name TEXT NOT NULL,
    symbols TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (staff_id, name)
);
CREATE TABLE IF NOT EXISTS equity_holdings (
    basket_id TEXT NOT NULL REFERENCES equity_baskets(id) ON DELETE CASCADE,
    symbol TEXT NOT NULL,
    qty REAL,
    buy_price REAL,
    PRIMARY KEY (basket_id, symbol)
);
CREATE TABLE IF NOT EXISTS equity_seed_done (basket_id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS equity_items (
    id TEXT PRIMARY KEY,
    staff_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    symbol TEXT NOT NULL,
    data TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_equity_items ON equity_items (staff_id, kind, symbol);
"""
_LIVE_TABLES_READY: set[str] = set()


def _utcnow() -> str:
    return datetime.now(UTC).isoformat()


def _new_id() -> str:
    return uuid.uuid4().hex


class BackofficeRepository:
    """Repository handling all backoffice queries and transactions."""

    # MF facet lists (AMCs, categories, plan counts) change only when the AMFI
    # feed refreshes, so cache them briefly to avoid 3 heavy scans per request.
    _MF_FACETS_TTL_SECONDS = 3600.0

    def __init__(self) -> None:
        ensure_backoffice_schema()
        self._mf_facets_cache: dict[str, Any] | None = None
        self._mf_facets_cached_at: float = 0.0

    def _conn(self):
        ensure_backoffice_schema()
        conn = _sqlite.get_default_connection()
        key = str(_sqlite.get_default_db_path())
        if key not in _LIVE_TABLES_READY:
            try:
                # Tables added after the 0005 migration are created lazily so existing volumes need no migration.
                with conn:
                    for stmt in _LIVE_TABLES_SQL.strip().split(";"):
                        if stmt.strip():
                            conn.execute(stmt)
                    cols = {r["name"] for r in conn.execute("PRAGMA table_info(mf_schemes)").fetchall()}
                    if "base_key" not in cols:
                        conn.execute("ALTER TABLE mf_schemes ADD COLUMN base_key TEXT")
                    if "scheme_option" not in cols:
                        conn.execute("ALTER TABLE mf_schemes ADD COLUMN scheme_option TEXT")
                    if "isin_reinvest" not in cols:
                        conn.execute("ALTER TABLE mf_schemes ADD COLUMN isin_reinvest TEXT")
                    ecols = {r["name"] for r in conn.execute("PRAGMA table_info(equity_baskets)").fetchall()}
                    if "parent_id" not in ecols:  # equity folders: a folder is a row with kind='folder'; baskets/folders point at it
                        conn.execute("ALTER TABLE equity_baskets ADD COLUMN parent_id TEXT")
                    if "kind" not in ecols:
                        conn.execute("ALTER TABLE equity_baskets ADD COLUMN kind TEXT NOT NULL DEFAULT 'basket'")
                _LIVE_TABLES_READY.add(key)
            except sqlite3.OperationalError as e:
                logger.error("Failed to init live backoffice tables (disk full or DB error): %s", e)
        return conn

    # --- Sources & Health ---

    def list_sources(self) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            rows = [dict(r) for r in conn.execute("SELECT * FROM source_registry ORDER BY name ASC").fetchall()]
            for r in rows:
                # "ready" is only earned by a successful run; a seeded default must not read as verified.
                if r.get("health_status") == "ready" and not r.get("last_success_at"):
                    r["health_status"] = "pending"
            return rows
        finally:
            conn.close()

    def get_source(self, source_id: str) -> dict[str, Any] | None:
        conn = self._conn()
        try:
            row = conn.execute("SELECT * FROM source_registry WHERE id = ?", (source_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def update_source_health(
        self,
        source_id: str,
        status: str,
        error_message: str | None = None,
        success: bool = True,
    ) -> None:
        conn = self._conn()
        now = _utcnow()
        try:
            with conn:
                if success:
                    conn.execute(
                        """
                        UPDATE source_registry
                        SET health_status = ?, last_attempt_at = ?, last_success_at = ?, error_message = NULL, updated_at = ?
                        WHERE id = ?
                        """,
                        (status, now, now, now, source_id),
                    )
                else:
                    conn.execute(
                        """
                        UPDATE source_registry
                        SET health_status = ?, last_attempt_at = ?, error_message = ?, updated_at = ?
                        WHERE id = ?
                        """,
                        (status, now, error_message, now, source_id),
                    )
        finally:
            conn.close()

    # --- Observations & Market Series ---

    def upsert_observations(self, observations: list[Any]) -> int:
        if not observations:
            return 0
        conn = self._conn()
        count = 0
        now = _utcnow()
        try:
            with conn:
                for obs in observations:
                    # Collectors pass either NormalizedObservation objects or plain dicts (NSE); read both the same way.
                    def field(name: str, default: Any = None, _o: Any = obs) -> Any:
                        return _o.get(name, default) if isinstance(_o, dict) else getattr(_o, name, default)

                    inst_id, observed_at = field("instrument_id"), field("observed_at")
                    val_num, val_txt = field("value_numeric"), field("value_text")
                    freq = field("frequency", "daily")
                    vintage = field("vintage", "initial")
                    prov = field("provenance", "automated")
                    flags = field("quality_flags", "ok")

                    conn.execute(
                        """
                        INSERT INTO observations (
                            instrument_id, observed_at, fetched_at, value_numeric, value_text,
                            frequency, vintage, provenance, quality_flags
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(instrument_id, observed_at, vintage, provenance) DO UPDATE SET
                            value_numeric=excluded.value_numeric,
                            value_text=excluded.value_text,
                            fetched_at=excluded.fetched_at,
                            quality_flags=excluded.quality_flags
                        """,
                        (inst_id, observed_at, now, val_num, val_txt, freq, vintage, prov, flags),
                    )
                    count += 1
            return count
        finally:
            conn.close()

    def get_latest_observation(self, instrument_id: str) -> dict[str, Any] | None:
        conn = self._conn()
        try:
            row = conn.execute(
                "SELECT * FROM observations WHERE instrument_id = ? ORDER BY observed_at DESC LIMIT 1",
                (instrument_id,),
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_previous_observation(self, instrument_id: str, before: str) -> dict[str, Any] | None:
        conn = self._conn()
        try:
            row = conn.execute(
                "SELECT * FROM observations WHERE instrument_id = ? AND observed_at < ? AND value_numeric IS NOT NULL "
                "ORDER BY observed_at DESC LIMIT 1",
                (instrument_id, before),
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_observations_series(
        self,
        instrument_id: str,
        start_date: str | None = None,
        end_date: str | None = None,
        limit: int = 500,
    ) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            query = "SELECT * FROM observations WHERE instrument_id = ?"
            params: list[Any] = [instrument_id]
            if start_date:
                query += " AND observed_at >= ?"
                params.append(start_date)
            if end_date:
                query += " AND observed_at <= ?"
                params.append(end_date)
            query += " ORDER BY observed_at ASC LIMIT ?"
            params.append(limit)

            rows = conn.execute(query, tuple(params)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # --- Instruments ---

    def list_instruments(self, asset_class: str | None = None) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            if asset_class:
                rows = conn.execute("SELECT * FROM instrument_registry WHERE asset_class = ? ORDER BY symbol ASC", (asset_class,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM instrument_registry ORDER BY symbol ASC").fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # --- Option Snapshots & Contracts ---

    def save_option_snapshot(
        self,
        snapshot: dict[str, Any],
        contracts: list[dict[str, Any]],
    ) -> str:
        snap_id = snapshot.get("id") or _new_id()
        now = _utcnow()
        conn = self._conn()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO option_snapshots (
                        id, exchange, underlying_symbol, underlying_price,
                        snapshot_timestamp, fetched_at, source, pcr_oi, pcr_volume,
                        total_call_oi, total_put_oi, total_call_volume, total_put_volume
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        snap_id,
                        snapshot.get("exchange", "NSE"),
                        snapshot.get("underlying_symbol", "NIFTY"),
                        snapshot.get("underlying_price"),
                        snapshot.get("snapshot_timestamp", now),
                        now,
                        snapshot.get("source", "manual_import"),
                        snapshot.get("pcr_oi"),
                        snapshot.get("pcr_volume"),
                        snapshot.get("total_call_oi"),
                        snapshot.get("total_put_oi"),
                        snapshot.get("total_call_volume"),
                        snapshot.get("total_put_volume"),
                    ),
                )
                for c in contracts:
                    c_id = c.get("id") or _new_id()
                    conn.execute(
                        """
                        INSERT INTO option_contracts (
                            id, snapshot_id, exchange, underlying_symbol, expiry_date,
                            strike_price, option_type, contract_id, lot_size,
                            last_price, oi, oi_change, volume, implied_vol
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            c_id,
                            snap_id,
                            c.get("exchange", "NSE"),
                            c.get("underlying_symbol", "NIFTY"),
                            c.get("expiry_date"),
                            c.get("strike_price"),
                            c.get("option_type"),
                            c.get("contract_id"),
                            c.get("lot_size", 1),
                            c.get("last_price"),
                            c.get("oi", 0),
                            c.get("oi_change", 0),
                            c.get("volume", 0),
                            c.get("implied_vol"),
                        ),
                    )
            return snap_id
        finally:
            conn.close()

    def get_latest_option_snapshot(self, underlying: str = "NIFTY") -> dict[str, Any] | None:
        conn = self._conn()
        try:
            row = conn.execute(
                "SELECT * FROM option_snapshots WHERE underlying_symbol = ? ORDER BY snapshot_timestamp DESC LIMIT 1",
                (underlying,),
            ).fetchone()
            if not row:
                return None
            snap = dict(row)
            c_rows = conn.execute(
                "SELECT * FROM option_contracts WHERE snapshot_id = ? ORDER BY strike_price ASC",
                (snap["id"],),
            ).fetchall()
            snap["contracts"] = [dict(r) for r in c_rows]
            return snap
        finally:
            conn.close()

    # --- Institutional Flows ---

    def upsert_flows(self, flow_records: list[dict[str, Any]]) -> int:
        if not flow_records:
            return 0
        conn = self._conn()
        now = _utcnow()
        count = 0
        try:
            with conn:
                for f in flow_records:
                    f_id = f.get("id") or _new_id()
                    gross_buy = float(f["gross_buy"]) if f.get("gross_buy") is not None else None
                    gross_sell = float(f["gross_sell"]) if f.get("gross_sell") is not None else None
                    net = float(f["net"]) if f.get("net") is not None else None
                    conn.execute(
                        """
                        INSERT INTO flows (
                            id, source_id, report_date, category, segment,
                            gross_buy, gross_sell, net, unit, status, vintage, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(report_date, category, segment) DO UPDATE SET
                            source_id = excluded.source_id,
                            gross_buy = excluded.gross_buy,
                            gross_sell = excluded.gross_sell,
                            net = excluded.net,
                            unit = excluded.unit,
                            status = excluded.status,
                            vintage = excluded.vintage,
                            created_at = excluded.created_at
                        """,
                        (
                            f_id,
                            f.get("source_id", "SRC_NSE_FNO"),
                            f["report_date"],
                            f["category"],
                            f.get("segment", "equity_cash"),
                            gross_buy,
                            gross_sell,
                            net,
                            f.get("unit", "inr_crore"),
                            f.get("status", "provisional"),
                            f.get("vintage", "initial"),
                            now,
                        ),
                    )
                    count += 1
            return count
        finally:
            conn.close()

    def replace_flows(self, flow_records: list[dict[str, Any]]) -> int:
        """Idempotent flow upsert keyed on (report_date, category, segment) in a single transaction."""
        return self.upsert_flows(flow_records)

    def has_flow_for_date(self, report_date: str) -> bool:
        """Check if both FII and DII rows exist for given report_date."""
        conn = self._conn()
        try:
            row = conn.execute(
                "SELECT COUNT(DISTINCT category) FROM flows WHERE report_date = ?",
                (report_date,),
            ).fetchone()
            return (row[0] if row else 0) >= 2
        finally:
            conn.close()

    def list_flows(
        self,
        start_date: str | None = None,
        end_date: str | None = None,
        limit: int = 2000,
    ) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            # Default to last 365 days if neither date is supplied
            if not start_date and not end_date:
                d365 = (datetime.now(UTC).date() - timedelta(days=365)).isoformat()
                start_date = d365

            query = "SELECT * FROM flows"
            params: list[Any] = []
            clauses: list[str] = []

            if start_date:
                clauses.append("report_date >= ?")
                params.append(start_date)
            if end_date:
                clauses.append("report_date <= ?")
                params.append(end_date)

            if clauses:
                query += " WHERE " + " AND ".join(clauses)

            cap = min(max(1, limit), 2000)
            query += f" ORDER BY report_date DESC, category ASC LIMIT {cap}"
            rows = conn.execute(query, tuple(params)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def prune_option_snapshots(self, underlying: str, keep: int = 3) -> None:
        """Keep only the newest ``keep`` snapshots per underlying so live polling cannot grow the DB unbounded."""
        conn = self._conn()
        try:
            with conn:
                old = conn.execute(
                    "SELECT id FROM option_snapshots WHERE underlying_symbol = ? ORDER BY snapshot_timestamp DESC LIMIT -1 OFFSET ?",
                    (underlying, keep),
                ).fetchall()
                for row in old:
                    conn.execute("DELETE FROM option_contracts WHERE snapshot_id = ?", (row["id"],))
                    conn.execute("DELETE FROM option_snapshots WHERE id = ?", (row["id"],))
        finally:
            conn.close()

    def option_snapshot_age_seconds(self, underlying: str) -> float | None:
        """Seconds since the newest snapshot was fetched, or None when none exists."""
        conn = self._conn()
        try:
            row = conn.execute(
                "SELECT fetched_at FROM option_snapshots WHERE underlying_symbol = ? ORDER BY fetched_at DESC LIMIT 1",
                (underlying,),
            ).fetchone()
        finally:
            conn.close()
        if not row or not row["fetched_at"]:
            return None
        try:
            return (datetime.now(UTC) - datetime.fromisoformat(row["fetched_at"])).total_seconds()
        except ValueError:
            return None

    # --- Mutual fund schemes (AMFI) ---

    def replace_mf_schemes(self, schemes: list[dict[str, Any]]) -> int:
        if not schemes:
            return 0
        now = _utcnow()
        conn = self._conn()
        try:
            with conn:
                conn.executemany(
                    """
                    INSERT INTO mf_schemes (scheme_code, scheme_name, amc, category, plan, scheme_option, isin, isin_reinvest, latest_nav, nav_date, base_key, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(scheme_code) DO UPDATE SET
                        scheme_name=excluded.scheme_name, amc=excluded.amc, category=excluded.category,
                        plan=excluded.plan, scheme_option=excluded.scheme_option, isin=excluded.isin,
                        isin_reinvest=excluded.isin_reinvest, latest_nav=excluded.latest_nav,
                        nav_date=excluded.nav_date, base_key=excluded.base_key, updated_at=excluded.updated_at
                    """,
                    [
                        (
                            s["scheme_code"], s["scheme_name"], s.get("amc"), s.get("category"), s.get("plan"),
                            s.get("option") or s.get("scheme_option"), s.get("isin"), s.get("isin_reinvest"),
                            s.get("latest_nav"), s.get("latest_nav_date") or s.get("nav_date"),
                            mf_base_key(s["scheme_name"]), now,
                        )
                        for s in schemes
                    ],
                )
            # New AMFI data invalidates the cached facet lists.
            self._mf_facets_cache = None
            return len(schemes)
        finally:
            conn.close()

    def mf_ter_by_code(self) -> dict[str, float]:
        """scheme_code -> net expense ratio % (plan-specific) for every scheme with a TER on file."""
        conn = self._conn()
        try:
            rows = conn.execute(
                """
                SELECT s.scheme_code AS code,
                       CASE WHEN s.plan = 'Direct' THEN t.direct_ter_pct ELSE t.regular_ter_pct END AS ter
                FROM mf_schemes s JOIN mf_ter t ON t.base_key = s.base_key
                """
            ).fetchall()
            return {r["code"]: float(r["ter"]) for r in rows if r["ter"] is not None}
        finally:
            conn.close()

    def screening_consistency_map(self) -> dict[str, dict[str, Any]]:
        """MF Research V2: {scheme_code: consistency dict} from the nightly
        screening refresh. The metrics live inside mf_screening_metrics'
        provenance_json (no schema change, so existing databases need no
        migration); rows from before the V2 refresh simply have no entry and
        callers fall back to the live-NAV computation with a reason."""
        import json

        conn = self._conn()
        try:
            try:
                rows = conn.execute(
                    "SELECT scheme_code, provenance_json FROM mf_screening_metrics"
                ).fetchall()
            except Exception:
                return {}
            out: dict[str, dict[str, Any]] = {}
            for r in rows:
                try:
                    prov = json.loads(r["provenance_json"] or "{}")
                except Exception:
                    continue
                cons = prov.get("consistency")
                if isinstance(cons, dict):
                    out[str(r["scheme_code"])] = cons
            return out
        finally:
            conn.close()

    def upsert_benchmark_nav(self, instrument_id: str, points: list[dict[str, Any]]) -> int:
        """MF Research V2: store a TRI series in mf_benchmark_nav (date, value).
        Replaces the instrument's rows in one transaction; a failure writes
        nothing, so a half-downloaded series can never replace a good one."""
        conn = self._conn()
        try:
            with conn:
                conn.execute("DELETE FROM mf_benchmark_nav WHERE instrument_id = ?", (instrument_id,))
                for p in points:
                    conn.execute(
                        "INSERT INTO mf_benchmark_nav (instrument_id, date, nav, provenance) VALUES (?, ?, ?, ?)",
                        (instrument_id, p["date"], float(p["value"]), "niftyindices_tri"),
                    )
            return len(points)
        finally:
            conn.close()

    def benchmark_series(self, instrument_id: str) -> list[dict[str, Any]]:
        """MF Research V2: stored TRI points for one instrument, oldest first."""
        conn = self._conn()
        try:
            try:
                rows = conn.execute(
                    "SELECT date, nav FROM mf_benchmark_nav WHERE instrument_id = ? ORDER BY date ASC",
                    (instrument_id,),
                ).fetchall()
            except Exception:
                return []
            return [{"date": r["date"], "value": float(r["nav"])} for r in rows]
        finally:
            conn.close()

    def benchmark_nav_count(self) -> int:
        """MF Research V2: total stored TRI points (0 until the first ingest)."""
        conn = self._conn()
        try:
            try:
                return int(conn.execute("SELECT COUNT(*) FROM mf_benchmark_nav").fetchone()[0])
            except Exception:
                return 0
        finally:
            conn.close()

    def get_mf_schemes_by_codes(self, codes: list[str]) -> list[dict[str, Any]]:
        if not codes:
            return []
        conn = self._conn()
        try:
            placeholders = ",".join("?" for _ in codes)
            rows = conn.execute(
                f"""
                SELECT s.*,
                       CASE WHEN s.plan = 'Direct' THEN t.direct_ter_pct ELSE t.regular_ter_pct END AS ter_pct,
                       t.as_of AS ter_as_of
                FROM mf_schemes s LEFT JOIN mf_ter t ON t.base_key = s.base_key
                WHERE s.scheme_code IN ({placeholders})
                """,
                codes,
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def get_pms_apmi_by_ia_id(self, ia_id: str, as_on: str) -> dict[str, Any] | None:
        conn = self._conn()
        try:
            row = conn.execute(
                "SELECT * FROM pms_apmi_strategies WHERE ia_id = ? AND as_on = ? LIMIT 1",
                (ia_id, as_on),
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_pms_apmi_history(self, provider: str, strategy_name: str) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            rows = conn.execute(
                """
                SELECT * FROM pms_apmi_strategies
                WHERE provider = ? AND strategy_name = ?
                ORDER BY as_on ASC
                """,
                (provider, strategy_name),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def _mf_where(
        self, search: str | None, amc: str | None, category: str | None, plan: str | None,
        codes: Collection[str] | None = None,
    ) -> tuple[str, list[Any]]:
        clauses, params = [], []  # type: list[str], list[Any]
        if codes is not None:
            clauses.append(f"s.scheme_code IN ({','.join('?' for _ in codes)})")
            params += list(codes)
        if search:
            like = f"%{search.strip()}%"
            clauses.append(
                "(s.scheme_name LIKE ? OR s.scheme_code LIKE ? OR s.amc LIKE ? OR s.isin LIKE ? OR IFNULL(s.isin_reinvest,'') LIKE ?)"
            )
            params += [like, like, like, like, like]
        if amc:
            clauses.append("s.amc = ?")
            params.append(amc)
        if category:
            clauses.append("s.category = ?")
            params.append(category)
        if plan:
            clauses.append("s.plan = ?")
            params.append(plan)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        return where, params

    def search_mf_schemes(
        self,
        search: str | None,
        amc: str | None,
        category: str | None,
        limit: int,
        offset: int,
        plan: str | None = None,
        codes: Collection[str] | None = None,
    ) -> list[dict[str, Any]]:
        where, params = self._mf_where(search, amc, category, plan, codes)
        conn = self._conn()
        try:
            rows = conn.execute(
                f"""
                SELECT s.*,
                       s.scheme_option AS "option",
                       s.nav_date AS latest_nav_date,
                       CASE WHEN s.plan = 'Direct' THEN t.direct_ter_pct ELSE t.regular_ter_pct END AS ter_pct,
                       t.as_of AS ter_as_of
                FROM mf_schemes s LEFT JOIN mf_ter t ON t.base_key = s.base_key
                {where} ORDER BY s.scheme_name LIMIT ? OFFSET ?
                """,
                (*params, limit, offset),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def count_mf_schemes(
        self, search: str | None, amc: str | None, category: str | None, plan: str | None = None,
        codes: Collection[str] | None = None,
    ) -> int:
        where, params = self._mf_where(search, amc, category, plan, codes)
        conn = self._conn()
        try:
            row = conn.execute(f"SELECT COUNT(*) AS n FROM mf_schemes s {where}", params).fetchone()
            return int(row["n"] if row else 0)
        finally:
            conn.close()

    def mf_scheme_facets(self) -> dict[str, Any]:
        now = time.monotonic()
        if (
            self._mf_facets_cache is not None
            and (now - self._mf_facets_cached_at) < self._MF_FACETS_TTL_SECONDS
        ):
            return self._mf_facets_cache
        conn = self._conn()
        try:
            amcs = [
                r["amc"]
                for r in conn.execute(
                    "SELECT DISTINCT amc FROM mf_schemes WHERE amc IS NOT NULL AND TRIM(amc) != '' ORDER BY amc"
                ).fetchall()
            ]
            categories = [
                r["category"]
                for r in conn.execute(
                    "SELECT DISTINCT category FROM mf_schemes WHERE category IS NOT NULL AND TRIM(category) != '' ORDER BY category"
                ).fetchall()
            ]
            as_of_row = conn.execute("SELECT MAX(nav_date) AS m FROM mf_schemes").fetchone()
            plan_counts: dict[str, int] = {}
            for r in conn.execute("SELECT plan, COUNT(*) AS n FROM mf_schemes GROUP BY plan").fetchall():
                key = r["plan"] if r["plan"] else "Unclassified"
                plan_counts[key] = int(r["n"])
            result = {
                "amcs": amcs,
                "categories": categories,
                "as_of": as_of_row["m"] if as_of_row else None,
                "plan_counts": plan_counts,
            }
            self._mf_facets_cache = result
            self._mf_facets_cached_at = now
            return result
        finally:
            conn.close()

    def mf_identical_nav_pairs(self, limit: int = 50) -> list[dict[str, Any]]:
        """Growth/IDCW pairs (same base_key + plan) whose latest NAVs are identical.

        Identical NAVs are suspicious after any IDCW payout (the IDCW NAV should
        drop on distribution). Returns up to `limit` pairs for data QA.
        """
        conn = self._conn()
        try:
            rows = conn.execute(
                """
                SELECT g.scheme_code AS growth_code, g.scheme_name AS growth_name,
                       d.scheme_code AS idcw_code, d.scheme_name AS idcw_name,
                       g.latest_nav AS nav, g.nav_date AS nav_date, g.amc AS amc
                FROM mf_schemes g
                JOIN mf_schemes d
                  ON d.base_key = g.base_key
                 AND IFNULL(d.plan, '') = IFNULL(g.plan, '')
                 AND d.scheme_code != g.scheme_code
                WHERE g.scheme_option = 'Growth'
                  AND d.scheme_option IN ('IDCW', 'Dividend')
                  AND g.latest_nav IS NOT NULL
                  AND g.latest_nav = d.latest_nav
                  AND g.latest_nav > 0
                ORDER BY g.scheme_name
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def replace_mf_ter(self, rows: list[dict[str, Any]]) -> int:
        if not rows:
            return 0
        now = _utcnow()
        conn = self._conn()
        try:
            with conn:
                conn.executemany(
                    """
                    INSERT INTO mf_ter (base_key, scheme_name, regular_ter_pct, direct_ter_pct, as_of, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(base_key) DO UPDATE SET
                        scheme_name=excluded.scheme_name, regular_ter_pct=excluded.regular_ter_pct,
                        direct_ter_pct=excluded.direct_ter_pct, as_of=excluded.as_of, updated_at=excluded.updated_at
                    """,
                    [(r["base_key"], r["scheme_name"], r["regular_ter_pct"], r["direct_ter_pct"], r["as_of"], now) for r in rows],
                )
            return len(rows)
        finally:
            conn.close()

    # --- PMS industry universe (APMI) ---

    _PMS_RETURN_COLS = (
        "return_1m", "return_3m", "return_6m", "return_9m", "return_1y",
        "return_2y", "return_3y", "return_4y", "return_5y", "return_since_inception",
    )

    def replace_pms_universe(self, as_on: str, providers: list[dict[str, Any]], strategies: list[dict[str, Any]], benchmarks: list[dict[str, Any]] | None = None) -> int:
        """Replace the provider list and that month's strategy rows (older months are kept as history)."""
        now = _utcnow()
        cols = self._PMS_RETURN_COLS
        conn = self._conn()
        try:
            biggest = conn.execute("SELECT COALESCE(MAX(n), 0) FROM (SELECT COUNT(*) n FROM pms_apmi_strategies WHERE as_on <> ? GROUP BY as_on)", (as_on,)).fetchone()[0]
            if len(strategies) * 2 < biggest:  # partial APMI scrape: keep what we have rather than shrink the universe
                logging.getLogger(__name__).warning("APMI %s has %d strategies vs %d in earlier months; not stored", as_on, len(strategies), biggest)
                return 0
            with conn:
                conn.execute("DELETE FROM pms_providers")
                conn.executemany(
                    "INSERT INTO pms_providers (apmi_id, name, updated_at) VALUES (?, ?, ?)",
                    [(p["apmi_id"], p["name"], now) for p in providers],
                )
                conn.execute("DELETE FROM pms_apmi_strategies WHERE as_on = ?", (as_on,))
                conn.executemany(
                    f"""
                    INSERT OR REPLACE INTO pms_apmi_strategies
                    (provider, strategy_name, strategy_type, service_type, as_on, ia_id, aum_crore, {", ".join(cols)}, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, {", ".join("?" for _ in cols)}, ?)
                    """,
                    [
                        (
                            s["provider"], s["strategy_name"], s["strategy_type"], s["service_type"], as_on,
                            s.get("ia_id"), s.get("aum_crore"), *(s.get(c) for c in cols), now,
                        )
                        for s in strategies
                    ],
                )
                if benchmarks:
                    conn.execute("DELETE FROM pms_apmi_benchmarks WHERE as_on = ?", (as_on,))
                    conn.executemany(
                        "INSERT OR REPLACE INTO pms_apmi_benchmarks (as_on, name, data) VALUES (?, ?, ?)",
                        [(as_on, b["name"], json.dumps(b)) for b in benchmarks],
                    )
            return len(strategies)
        finally:
            conn.close()

    def list_pms_benchmarks(self, as_on: str | None) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            return [json.loads(r[0]) for r in conn.execute("SELECT data FROM pms_apmi_benchmarks WHERE as_on = ? ORDER BY rowid", (as_on,)).fetchall()]
        finally:
            conn.close()

    def pms_as_on_months(self) -> set[str]:
        conn = self._conn()
        try:
            return {r[0] for r in conn.execute("SELECT DISTINCT as_on FROM pms_apmi_strategies").fetchall()}
        finally:
            conn.close()

    # --- Factsheets ---

    def upsert_factsheet(self, source_key: str, f: Any) -> bool:
        """Insert a newly seen factsheet (True) or just refresh verified_at on a known one (False)."""
        now = _utcnow()
        conn = self._conn()
        try:
            with conn:
                cur = conn.execute("UPDATE factsheets SET verified_at = ?, url = ? WHERE source_key = ? AND period = ?", (now, f.url, source_key, f.period))
                if cur.rowcount:
                    return False
                conn.execute(
                    "INSERT INTO factsheets (source_key, period, title, url, size_bytes, sha256, archived_path, first_seen_at, verified_at) VALUES (?,?,?,?,?,?,?,?,?)",
                    (source_key, f.period, f.title, f.url, f.size_bytes, f.sha256, f.archived_path, now, now),
                )
                return True
        finally:
            conn.close()

    def get_mf_scheme_amc(self, scheme_code: str) -> str | None:
        conn = self._conn()
        try:
            row = conn.execute("SELECT amc FROM mf_schemes WHERE scheme_code = ?", (scheme_code,)).fetchone()
            return row[0] if row else None
        finally:
            conn.close()

    def factsheet_periods(self, source_key: str) -> set[str]:
        conn = self._conn()
        try:
            return {r[0] for r in conn.execute("SELECT period FROM factsheets WHERE source_key = ?", (source_key,)).fetchall()}
        finally:
            conn.close()

    def list_factsheets(self, source_key: str) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            rows = conn.execute("SELECT * FROM factsheets WHERE source_key = ? ORDER BY period DESC", (source_key,)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def get_factsheet(self, factsheet_id: int) -> dict[str, Any] | None:
        conn = self._conn()
        try:
            row = conn.execute("SELECT * FROM factsheets WHERE id = ?", (factsheet_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def latest_pms_as_on(self) -> str | None:
        """Newest month with a usable universe. A month holding under half the strategies of the largest recent month is a
        partial APMI ingest (it once hid ~1,850 strategies behind a single row), so it is skipped until it fills up."""
        conn = self._conn()
        try:
            rows = conn.execute(
                "SELECT as_on, COUNT(*) AS n FROM pms_apmi_strategies GROUP BY as_on ORDER BY as_on DESC LIMIT 6"
            ).fetchall()
            biggest = max((r["n"] for r in rows), default=0)
            return next((r["as_on"] for r in rows if r["n"] * 2 >= biggest), None)
        finally:
            conn.close()

    def list_pms_cached_benchmarks(self) -> dict[str, str]:
        """ia_id -> benchmark name from cached APMI strategy pages (only where a source name exists)."""
        conn = self._conn()
        try:
            rows = conn.execute("SELECT ia_id, detail_json FROM pms_strategy_details").fetchall()
        finally:
            conn.close()
        out: dict[str, str] = {}
        for row in rows:
            try:
                detail = json.loads(row["detail_json"])
            except (TypeError, ValueError):
                continue
            benchmark = (detail.get("benchmark") or "").strip() if isinstance(detail, dict) else ""
            if benchmark and benchmark.upper() not in {"NA", "N/A", "NIL", "-"}:
                out[str(row["ia_id"])] = benchmark
        return out

    def list_pms_cached_managers(self) -> dict[str, str]:
        """ia_id -> fund manager / principal officer from cached APMI strategy pages."""
        conn = self._conn()
        try:
            rows = conn.execute("SELECT ia_id, detail_json FROM pms_strategy_details").fetchall()
        finally:
            conn.close()
        out: dict[str, str] = {}
        for row in rows:
            try:
                detail = json.loads(row["detail_json"])
            except (TypeError, ValueError):
                continue
            name = (detail.get("fund_manager") or "").strip() if isinstance(detail, dict) else ""
            if name:
                out[str(row["ia_id"])] = name
        return out

    def list_pms_cached_inceptions(self) -> dict[str, str]:
        """ia_id -> inception date from cached APMI strategy pages."""
        conn = self._conn()
        try:
            rows = conn.execute("SELECT ia_id, detail_json FROM pms_strategy_details").fetchall()
        finally:
            conn.close()
        out: dict[str, str] = {}
        for row in rows:
            try:
                detail = json.loads(row["detail_json"])
            except (TypeError, ValueError):
                continue
            date_val = (detail.get("inception_date") or "").strip() if isinstance(detail, dict) else ""
            if date_val and date_val.upper() not in {"NA", "N/A", "NIL", "-"}:
                out[str(row["ia_id"])] = date_val
        return out

    def list_pms_universe_strategies(self, as_on: str | None = None) -> list[dict[str, Any]]:
        as_on = as_on or self.latest_pms_as_on()
        if not as_on:
            return []
        conn = self._conn()
        try:
            rows = conn.execute(
                "SELECT * FROM pms_apmi_strategies WHERE as_on = ? ORDER BY aum_crore IS NULL, aum_crore DESC", (as_on,)
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def list_pms_providers(self, as_on: str | None = None) -> list[dict[str, Any]]:
        """Every APMI provider with strategy count and total AUM for ``as_on`` (zero when it reported nothing)."""
        as_on = as_on or self.latest_pms_as_on() or ""
        conn = self._conn()
        try:
            rows = conn.execute(
                """
                SELECT p.apmi_id, p.name,
                       COUNT(s.strategy_name) AS strategy_count,
                       COALESCE(SUM(s.aum_crore), 0) AS total_aum_crore,
                       GROUP_CONCAT(DISTINCT s.strategy_type) AS strategy_types
                FROM pms_providers p
                LEFT JOIN pms_apmi_strategies s ON s.provider = p.name AND s.as_on = ?
                GROUP BY p.apmi_id, p.name
                ORDER BY total_aum_crore DESC, p.name ASC
                """,
                (as_on,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def get_pms_strategy_detail_cache(self, ia_id: str) -> tuple[dict[str, Any], float] | None:
        """Cached APMI strategy-page facts and their age in seconds."""
        conn = self._conn()
        try:
            row = conn.execute("SELECT detail_json, fetched_at FROM pms_strategy_details WHERE ia_id = ?", (ia_id,)).fetchone()
        finally:
            conn.close()
        if not row:
            return None
        try:
            age = (datetime.now(UTC) - datetime.fromisoformat(row["fetched_at"])).total_seconds()
            return json.loads(row["detail_json"]), age
        except (ValueError, TypeError):
            return None

    def put_pms_strategy_detail_cache(self, ia_id: str, detail: dict[str, Any]) -> None:
        conn = self._conn()
        try:
            with conn:
                conn.execute(
                    "INSERT INTO pms_strategy_details (ia_id, detail_json, fetched_at) VALUES (?, ?, ?) "
                    "ON CONFLICT(ia_id) DO UPDATE SET detail_json=excluded.detail_json, fetched_at=excluded.fetched_at",
                    (ia_id, json.dumps(detail), _utcnow()),
                )
        finally:
            conn.close()

    def list_pms_strategy_history(self, ia_id: str) -> list[dict[str, Any]]:
        """Every stored monthly row for a strategy, newest first."""
        conn = self._conn()
        try:
            rows = conn.execute(
                "SELECT * FROM pms_apmi_strategies WHERE ia_id = ? ORDER BY as_on DESC, aum_crore DESC", (ia_id,)
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def list_provider_strategies(self, provider: str, as_on: str, exclude_ia_id: str | None = None) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            rows = conn.execute(
                "SELECT * FROM pms_apmi_strategies WHERE provider = ? AND as_on = ? AND COALESCE(ia_id,'') != ? "
                "ORDER BY aum_crore IS NULL, aum_crore DESC",
                (provider, as_on, exclude_ia_id or ""),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # --- News (RSS) ---

    def upsert_news(self, items: list[dict[str, Any]], keep: int = 600) -> int:
        if not items:
            return 0
        now = _utcnow()
        conn = self._conn()
        try:
            with conn:
                conn.executemany(
                    """
                    INSERT INTO news_items (id, source_id, source_name, category, title, link, summary, published_at, fetched_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET title=excluded.title, summary=excluded.summary, fetched_at=excluded.fetched_at
                    """,
                    [
                        (i["id"], i["source_id"], i["source_name"], i["category"], i["title"], i["link"], i.get("summary"), i.get("published_at"), now)
                        for i in items
                    ],
                )
                conn.execute(
                    "DELETE FROM news_items WHERE id NOT IN (SELECT id FROM news_items ORDER BY COALESCE(published_at, fetched_at) DESC LIMIT ?)",
                    (keep,),
                )
            return len(items)
        finally:
            conn.close()

    def list_news(self, limit: int = 40, category: str | None = None, source_id: str | None = None) -> list[dict[str, Any]]:
        clauses, params = [], []  # type: list[str], list[Any]
        if category:
            clauses.append("category = ?")
            params.append(category)
        if source_id:
            clauses.append("source_id = ?")
            params.append(source_id)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        conn = self._conn()
        try:
            rows = conn.execute(
                f"SELECT * FROM news_items {where} ORDER BY COALESCE(published_at, fetched_at) DESC LIMIT ?",
                (*params, limit),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # --- PMS Strategy Observations ---

    def list_pms_strategies(self, provider: str | None = None) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            if provider:
                rows = conn.execute(
                    "SELECT * FROM pms_strategy_observations WHERE provider = ? ORDER BY strategy_name ASC",
                    (provider,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM pms_strategy_observations ORDER BY report_month DESC, provider ASC",
                ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def mf_inputs_stamp(self) -> tuple:
        """Cheap fingerprint of the manager and TER tables that feed the scored screener frame, so a cached frame notices edits."""
        conn = self._conn()
        try:
            m = conn.execute("SELECT COUNT(*), MAX(updated_at) FROM mf_managers").fetchone()
            t = conn.execute("SELECT COUNT(*), MAX(as_of), SUM(regular_ter_pct), SUM(direct_ter_pct) FROM mf_ter").fetchone()
            return (*tuple(m), *tuple(t))
        finally:
            conn.close()

    def list_mf_managers(self) -> dict[str, dict[str, Any]]:
        conn = self._conn()
        try:
            rows = conn.execute("SELECT * FROM mf_managers").fetchall()
            return {r["scheme_code"]: dict(r) for r in rows}
        finally:
            conn.close()

    def upsert_mf_managers(self, managers: list[dict[str, Any]]) -> int:
        conn = self._conn()
        now = _utcnow()
        count = 0
        try:
            with conn:
                for m in managers:
                    conn.execute(
                        """
                        INSERT INTO mf_managers (scheme_code, manager_name, manager_start, source, provenance, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                        ON CONFLICT(scheme_code) DO UPDATE SET
                            manager_name=excluded.manager_name,
                            manager_start=excluded.manager_start,
                            source=excluded.source,
                            provenance=excluded.provenance,
                            updated_at=excluded.updated_at
                        """,
                        (
                            m["scheme_code"],
                            m["manager_name"],
                            m.get("manager_start"),
                            m.get("source", "manual_import"),
                            m.get("provenance", "manual"),
                            now,
                        ),
                    )
                    count += 1
            return count
        finally:
            conn.close()

    def update_mf_manager_start(self, updates: list[dict[str, Any]]) -> int:
        conn = self._conn()
        now = _utcnow()
        count = 0
        try:
            with conn:
                for u in updates:
                    cur = conn.execute(
                        """
                        UPDATE mf_managers
                        SET manager_start = ?, source = ?, provenance = ?, updated_at = ?
                        WHERE scheme_code = ?
                        """,
                        (
                            u["manager_start"],
                            u.get("source"),
                            u.get("provenance"),
                            now,
                            str(u["scheme_code"]),
                        ),
                    )
                    count += cur.rowcount
            return count
        finally:
            conn.close()

    def list_external_quartiles(self, window_years: int = 2) -> dict[str, dict[str, Any]]:
        conn = self._conn()
        try:
            rows = conn.execute(
                "SELECT * FROM mf_quartile_external WHERE window_years = ? ORDER BY as_of DESC",
                (window_years,),
            ).fetchall()
            out: dict[str, dict[str, Any]] = {}
            for r in rows:
                code = r["scheme_code"]
                if code not in out:
                    out[code] = dict(r)
            return out
        finally:
            conn.close()

    def upsert_mf_quartiles(self, quartiles: list[dict[str, Any]]) -> int:
        conn = self._conn()
        now = _utcnow()
        count = 0
        try:
            with conn:
                for q in quartiles:
                    conn.execute(
                        """
                        INSERT INTO mf_quartile_external (scheme_code, window_years, as_of, quartile, source, source_url, fetched_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(scheme_code, window_years, as_of) DO UPDATE SET
                            quartile=excluded.quartile,
                            source=excluded.source,
                            source_url=excluded.source_url,
                            fetched_at=excluded.fetched_at
                        """,
                        (
                            q["scheme_code"],
                            int(q.get("window_years", 2)),
                            q["as_of"],
                            int(q["quartile"]),
                            q.get("source", "manual_import"),
                            q.get("source_url"),
                            now,
                        ),
                    )
                    count += 1
            return count
        finally:
            conn.close()

    def upsert_pms_strategies(self, strategies: list[dict[str, Any]]) -> int:
        conn = self._conn()
        now = _utcnow()
        count = 0
        try:
            with conn:
                for s in strategies:
                    s_id = s.get("id") or _new_id()
                    conn.execute(
                        """
                        INSERT INTO pms_strategy_observations (
                            id, provider, strategy_name, approach, category,
                            report_month, aum_crore, return_1m, return_3m, return_6m,
                            return_1y, cagr_3y, cagr_5y, benchmark_name, benchmark_return_1y,
                            source, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            s_id,
                            s["provider"],
                            s["strategy_name"],
                            s.get("approach"),
                            s.get("category"),
                            s["report_month"],
                            s.get("aum_crore"),
                            s.get("return_1m"),
                            s.get("return_3m"),
                            s.get("return_6m"),
                            s.get("return_1y"),
                            s.get("cagr_3y"),
                            s.get("cagr_5y"),
                            s.get("benchmark_name"),
                            s.get("benchmark_return_1y"),
                            s.get("source", "APMI"),
                            now,
                        ),
                    )
                    count += 1
            return count
        finally:
            conn.close()

    # --- Client PMS Portfolio Records ---

    def list_pms_accounts(self) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            rows = conn.execute("SELECT * FROM pms_accounts ORDER BY created_at DESC").fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def get_pms_account_tracker(self, account_id: str) -> dict[str, Any] | None:
        conn = self._conn()
        try:
            acc_row = conn.execute("SELECT * FROM pms_accounts WHERE id = ?", (account_id,)).fetchone()
            if not acc_row:
                return None
            acc = dict(acc_row)

            # Positions
            pos_rows = conn.execute(
                "SELECT * FROM portfolio_positions WHERE account_id = ? ORDER BY valuation_date DESC, market_value_paise DESC",
                (account_id,),
            ).fetchall()
            acc["positions"] = [dict(r) for r in pos_rows]

            # Cash flows
            flow_rows = conn.execute(
                "SELECT * FROM portfolio_cashflows WHERE account_id = ? ORDER BY flow_date ASC",
                (account_id,),
            ).fetchall()
            acc["cashflows"] = [dict(r) for r in flow_rows]

            # Valuations
            val_rows = conn.execute(
                "SELECT * FROM portfolio_valuations WHERE account_id = ? ORDER BY valuation_date DESC",
                (account_id,),
            ).fetchall()
            acc["valuations"] = [dict(r) for r in val_rows]

            return acc
        finally:
            conn.close()

    def add_portfolio_positions(self, positions: list[dict[str, Any]]) -> int:
        conn = self._conn()
        now = _utcnow()
        count = 0
        try:
            with conn:
                for p in positions:
                    p_id = p.get("id") or _new_id()
                    conn.execute(
                        """
                        INSERT INTO portfolio_positions (
                            id, account_id, valuation_date, security_type, symbol_or_isin,
                            security_name, quantity, cost_price_paise, market_price_paise,
                            market_value_paise, weight_pct, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            p_id,
                            p["account_id"],
                            p["valuation_date"],
                            p.get("security_type", "equity"),
                            p["symbol_or_isin"],
                            p["security_name"],
                            float(p["quantity"]),
                            int(p.get("cost_price_paise") or 0),
                            int(p.get("market_price_paise") or 0),
                            int(p["market_value_paise"]),
                            p.get("weight_pct"),
                            now,
                        ),
                    )
                    count += 1
            return count
        finally:
            conn.close()

    def add_portfolio_cashflows(self, flows: list[dict[str, Any]]) -> int:
        conn = self._conn()
        now = _utcnow()
        count = 0
        try:
            with conn:
                for f in flows:
                    f_id = f.get("id") or _new_id()
                    conn.execute(
                        """
                        INSERT INTO portfolio_cashflows (
                            id, account_id, flow_date, flow_type, amount_paise, description, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            f_id,
                            f["account_id"],
                            f["flow_date"],
                            f.get("flow_type", "contribution"),
                            int(f["amount_paise"]),
                            f.get("description"),
                            now,
                        ),
                    )
                    count += 1
            return count
        finally:
            conn.close()

    # --- Watchlists & Research Notes ---

    def list_watchlists(self, staff_id: str) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            rows = conn.execute("SELECT * FROM watchlists WHERE staff_id = ? ORDER BY created_at DESC", (staff_id,)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def add_watchlist_item(self, staff_id: str, name: str, item_type: str, item_id: str) -> dict[str, Any]:
        conn = self._conn()
        wid = _new_id()
        now = _utcnow()
        try:
            with conn:
                conn.execute(
                    "INSERT INTO watchlists (id, staff_id, name, item_type, item_id, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (wid, staff_id, name, item_type, item_id, now),
                )
            return {"id": wid, "staff_id": staff_id, "name": name, "item_type": item_type, "item_id": item_id, "created_at": now}
        finally:
            conn.close()

    def delete_watchlist_item(self, item_id: str, staff_id: str) -> bool:
        conn = self._conn()
        try:
            with conn:
                cur = conn.execute("DELETE FROM watchlists WHERE id = ? AND staff_id = ?", (item_id, staff_id))
                return cur.rowcount > 0
        finally:
            conn.close()

    # --- MF Research shortlist (staff-private; never touches FH Recommended state) ---
    def list_mf_research_shortlist(self, staff_id: str) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            rows = conn.execute(
                "SELECT * FROM mf_research_shortlist WHERE staff_id = ? AND status = 'active' ORDER BY created_at DESC",
                (staff_id,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def add_mf_research_shortlist(self, staff_id: str, scheme_code: str, reason: str | None = None) -> dict[str, Any]:
        conn = self._conn()
        now = _utcnow()
        try:
            with conn:
                existing = conn.execute(
                    "SELECT * FROM mf_research_shortlist WHERE staff_id = ? AND scheme_code = ?",
                    (staff_id, scheme_code),
                ).fetchone()
                if existing:
                    # Re-adding a removed scheme reactivates the same row (one active row per staff + code).
                    conn.execute(
                        "UPDATE mf_research_shortlist SET status = 'active', reason = ?, updated_at = ? WHERE id = ?",
                        (reason if reason is not None else existing["reason"], now, existing["id"]),
                    )
                    row = dict(existing)
                    row.update({"status": "active", "reason": reason if reason is not None else existing["reason"], "updated_at": now})
                    return row
                sid = _new_id()
                conn.execute(
                    "INSERT INTO mf_research_shortlist (id, staff_id, scheme_code, reason, status, created_at, updated_at)"
                    " VALUES (?, ?, ?, ?, 'active', ?, ?)",
                    (sid, staff_id, scheme_code, reason, now, now),
                )
                return {"id": sid, "staff_id": staff_id, "scheme_code": scheme_code, "reason": reason,
                        "status": "active", "created_at": now, "updated_at": now}
        finally:
            conn.close()

    def remove_mf_research_shortlist(self, staff_id: str, scheme_code: str) -> bool:
        conn = self._conn()
        try:
            with conn:
                cur = conn.execute(
                    "UPDATE mf_research_shortlist SET status = 'removed', updated_at = ?"
                    " WHERE staff_id = ? AND scheme_code = ? AND status = 'active'",
                    (_utcnow(), staff_id, scheme_code),
                )
                return cur.rowcount > 0
        finally:
            conn.close()

    # --- Equity baskets (staff-private named lists of NSE symbols) ---
    def list_equity_baskets(self, staff_id: str) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            rows = conn.execute("SELECT id, name, symbols, parent_id, kind FROM equity_baskets WHERE staff_id = ? ORDER BY created_at",
                                (staff_id,)).fetchall()
            out = []
            for r in rows:
                hold = {h["symbol"]: {"qty": h["qty"], "buy_price": h["buy_price"]} for h in conn.execute(
                    "SELECT symbol, qty, buy_price FROM equity_holdings WHERE basket_id = ?", (r["id"],)).fetchall()}
                out.append({"id": r["id"], "name": r["name"], "symbols": json.loads(r["symbols"] or "[]"), "holdings": hold,
                            "parent_id": r["parent_id"], "kind": r["kind"]})
            return out
        finally:
            conn.close()

    def _is_folder(self, conn, staff_id: str, folder_id: str) -> bool:
        return conn.execute("SELECT 1 FROM equity_baskets WHERE id = ? AND staff_id = ? AND kind = 'folder'",
                            (folder_id, staff_id)).fetchone() is not None

    def create_equity_basket(self, staff_id: str, name: str, symbols: list[str], parent_id: str | None = None,
                             kind: str = "basket") -> dict[str, Any] | None:
        """None when the staff member already has an item with this name. ValueError for a bad parent."""
        conn = self._conn()
        bid, now = _new_id(), _utcnow()
        try:
            if parent_id and not self._is_folder(conn, staff_id, parent_id):
                raise ValueError("parent must be one of your folders")
            with conn:
                conn.execute("INSERT INTO equity_baskets (id, staff_id, name, symbols, created_at, updated_at, parent_id, kind)"
                             " VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (bid, staff_id, name, json.dumps(symbols), now, now, parent_id, kind))
            return {"id": bid, "name": name, "symbols": symbols, "holdings": {}, "parent_id": parent_id, "kind": kind}
        except sqlite3.IntegrityError:
            return None
        finally:
            conn.close()

    def rename_equity_basket(self, staff_id: str, basket_id: str, name: str) -> str:
        """'ok', 'missing' (not this staff member's) or 'dup' (name already used)."""
        conn = self._conn()
        try:
            with conn:
                n = conn.execute("UPDATE equity_baskets SET name = ?, updated_at = ? WHERE id = ? AND staff_id = ?",
                                 (name, _utcnow(), basket_id, staff_id)).rowcount
            return "ok" if n else "missing"
        except sqlite3.IntegrityError:
            return "dup"
        finally:
            conn.close()

    def set_equity_basket_symbols(self, staff_id: str, basket_id: str, symbols: list[str]) -> bool:
        conn = self._conn()
        try:
            with conn:
                ok = conn.execute("UPDATE equity_baskets SET symbols = ?, updated_at = ? WHERE id = ? AND staff_id = ? AND kind = 'basket'",
                                  (json.dumps(symbols), _utcnow(), basket_id, staff_id)).rowcount > 0
                if ok:  # drop holdings of removed symbols
                    keep = ",".join("?" * len(symbols))
                    conn.execute(f"DELETE FROM equity_holdings WHERE basket_id = ? AND symbol NOT IN ({keep})", (basket_id, *symbols))
                return ok
        finally:
            conn.close()

    def set_equity_holding(self, staff_id: str, basket_id: str, symbol: str, qty: float | None, buy_price: float | None) -> bool:
        """False when the basket is not this staff member's or does not contain the symbol."""
        conn = self._conn()
        try:
            with conn:
                row = conn.execute("SELECT symbols FROM equity_baskets WHERE id = ? AND staff_id = ?", (basket_id, staff_id)).fetchone()
                if not row or symbol not in json.loads(row["symbols"] or "[]"):
                    return False
                conn.execute("INSERT INTO equity_holdings (basket_id, symbol, qty, buy_price) VALUES (?, ?, ?, ?) "
                             "ON CONFLICT(basket_id, symbol) DO UPDATE SET qty = excluded.qty, buy_price = excluded.buy_price",
                             (basket_id, symbol, qty, buy_price))
            return True
        finally:
            conn.close()

    def seed_equity_basket_once(self, staff_id: str, name_prefix: str, holdings: list[tuple[str, float, float]]) -> None:
        """One-off backfill: fill the staff member's basket named <prefix>* with these holdings, once per basket."""
        conn = self._conn()
        try:
            with conn:
                for b in conn.execute("SELECT id, symbols FROM equity_baskets WHERE staff_id = ? AND lower(name) LIKE ?",
                                      (staff_id, name_prefix.lower() + "%")).fetchall():
                    if conn.execute("SELECT 1 FROM equity_seed_done WHERE basket_id = ?", (b["id"],)).fetchone():
                        continue
                    syms = json.loads(b["symbols"] or "[]")
                    syms += [h[0] for h in holdings if h[0] not in syms]
                    conn.execute("UPDATE equity_baskets SET symbols = ?, updated_at = ? WHERE id = ?", (json.dumps(syms), _utcnow(), b["id"]))
                    for sym, qty, px in holdings:
                        conn.execute("INSERT OR REPLACE INTO equity_holdings (basket_id, symbol, qty, buy_price) VALUES (?, ?, ?, ?)",
                                     (b["id"], sym, qty, px))
                    conn.execute("INSERT INTO equity_seed_done (basket_id) VALUES (?)", (b["id"],))
        finally:
            conn.close()

    def move_equity_item(self, staff_id: str, item_id: str, parent_id: str | None) -> str:
        """'ok', 'missing', or 'invalid' (target is not a folder, or the move would put a folder inside itself)."""
        conn = self._conn()
        try:
            with conn:
                if not conn.execute("SELECT 1 FROM equity_baskets WHERE id = ? AND staff_id = ?", (item_id, staff_id)).fetchone():
                    return "missing"
                if parent_id:
                    if not self._is_folder(conn, staff_id, parent_id):
                        return "invalid"
                    cur, hops = parent_id, 0
                    while cur and hops < 100:  # walk up from the target: meeting item_id means a cycle
                        if cur == item_id:
                            return "invalid"
                        row = conn.execute("SELECT parent_id FROM equity_baskets WHERE id = ?", (cur,)).fetchone()
                        cur, hops = (row["parent_id"] if row else None), hops + 1
                conn.execute("UPDATE equity_baskets SET parent_id = ?, updated_at = ? WHERE id = ? AND staff_id = ?",
                             (parent_id, _utcnow(), item_id, staff_id))
            return "ok"
        finally:
            conn.close()

    def delete_equity_basket(self, staff_id: str, basket_id: str) -> str:
        """'ok', 'missing', or 'notempty' (a folder that still has items: delete never cascades through a folder)."""
        conn = self._conn()
        try:
            with conn:
                if conn.execute("SELECT 1 FROM equity_baskets WHERE parent_id = ? AND staff_id = ?", (basket_id, staff_id)).fetchone():
                    return "notempty"
                return "ok" if conn.execute("DELETE FROM equity_baskets WHERE id = ? AND staff_id = ?",
                                    (basket_id, staff_id)).rowcount > 0 else "missing"
        finally:
            conn.close()

    # --- Equity watchlist / notes / price alerts: one staff-private table, kind = 'watch' | 'note' | 'alert' ---
    def list_equity_items(self, staff_id: str, kind: str, symbol: str | None = None) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            sql, args = "SELECT id, symbol, data, created_at FROM equity_items WHERE staff_id = ? AND kind = ?", [staff_id, kind]
            if symbol:
                sql, args = sql + " AND symbol = ?", args + [symbol]
            return [{"id": r["id"], "symbol": r["symbol"], "created_at": r["created_at"], **json.loads(r["data"] or "{}")}
                    for r in conn.execute(sql + " ORDER BY created_at DESC", args).fetchall()]
        finally:
            conn.close()

    def add_equity_item(self, staff_id: str, kind: str, symbol: str, data: dict[str, Any], unique: bool = False) -> str | None:
        """New item id; None when `unique` and the symbol is already there."""
        conn = self._conn()
        try:
            with conn:
                if unique and conn.execute("SELECT 1 FROM equity_items WHERE staff_id = ? AND kind = ? AND symbol = ?", (staff_id, kind, symbol)).fetchone():
                    return None
                iid = _new_id()
                conn.execute("INSERT INTO equity_items (id, staff_id, kind, symbol, data, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                             (iid, staff_id, kind, symbol, json.dumps(data), _utcnow()))
                return iid
        finally:
            conn.close()

    def update_equity_item(self, staff_id: str, kind: str, item_id: str, data: dict[str, Any]) -> bool:
        conn = self._conn()
        try:
            with conn:
                return conn.execute("UPDATE equity_items SET data = ? WHERE id = ? AND staff_id = ? AND kind = ?",
                                    (json.dumps(data), item_id, staff_id, kind)).rowcount > 0
        finally:
            conn.close()

    def delete_equity_item(self, staff_id: str, kind: str, key: str, by_symbol: bool = False) -> bool:
        conn = self._conn()
        try:
            with conn:
                col = "symbol" if by_symbol else "id"
                return conn.execute(f"DELETE FROM equity_items WHERE {col} = ? AND staff_id = ? AND kind = ?", (key, staff_id, kind)).rowcount > 0
        finally:
            conn.close()

    # --- MF Research watchlists (staff-private named lists of schemes) ---
    def list_mf_watchlists(self, staff_id: str) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            lists = [dict(r) for r in conn.execute(
                "SELECT id, name, created_at FROM mf_research_watchlists WHERE staff_id = ? ORDER BY created_at",
                (staff_id,)).fetchall()]
            for w in lists:
                w["codes"] = [r["scheme_code"] for r in conn.execute(
                    "SELECT scheme_code FROM mf_research_watchlist_items WHERE watchlist_id = ? ORDER BY created_at DESC",
                    (w["id"],)).fetchall()]
            return lists
        finally:
            conn.close()

    def create_mf_watchlist(self, staff_id: str, name: str) -> dict[str, Any] | None:
        """None when the staff member already has a list with this name."""
        conn = self._conn()
        wid, now = _new_id(), _utcnow()
        try:
            with conn:
                conn.execute("INSERT INTO mf_research_watchlists (id, staff_id, name, created_at) VALUES (?, ?, ?, ?)",
                             (wid, staff_id, name, now))
            return {"id": wid, "name": name, "created_at": now, "codes": []}
        except sqlite3.IntegrityError:
            return None
        finally:
            conn.close()

    def delete_mf_watchlist(self, staff_id: str, watchlist_id: str) -> bool:
        conn = self._conn()
        try:
            with conn:
                conn.execute("DELETE FROM mf_research_watchlist_items WHERE watchlist_id IN "
                             "(SELECT id FROM mf_research_watchlists WHERE id = ? AND staff_id = ?)", (watchlist_id, staff_id))
                return conn.execute("DELETE FROM mf_research_watchlists WHERE id = ? AND staff_id = ?",
                                    (watchlist_id, staff_id)).rowcount > 0
        finally:
            conn.close()

    def mf_watchlist_codes(self, staff_id: str, watchlist_id: str) -> list[str] | None:
        """Scheme codes of one of the staff member's lists; None when it is not theirs."""
        conn = self._conn()
        try:
            if not conn.execute("SELECT 1 FROM mf_research_watchlists WHERE id = ? AND staff_id = ?",
                                (watchlist_id, staff_id)).fetchone():
                return None
            return [r["scheme_code"] for r in conn.execute(
                "SELECT scheme_code FROM mf_research_watchlist_items WHERE watchlist_id = ?", (watchlist_id,)).fetchall()]
        finally:
            conn.close()

    def set_mf_watchlist_item(self, staff_id: str, watchlist_id: str, scheme_code: str, present: bool) -> bool:
        conn = self._conn()
        try:
            with conn:
                if not conn.execute("SELECT 1 FROM mf_research_watchlists WHERE id = ? AND staff_id = ?",
                                    (watchlist_id, staff_id)).fetchone():
                    return False
                if present:
                    conn.execute("INSERT OR IGNORE INTO mf_research_watchlist_items (watchlist_id, scheme_code, created_at)"
                                 " VALUES (?, ?, ?)", (watchlist_id, scheme_code, _utcnow()))
                else:
                    conn.execute("DELETE FROM mf_research_watchlist_items WHERE watchlist_id = ? AND scheme_code = ?",
                                 (watchlist_id, scheme_code))
                return True
        finally:
            conn.close()

    def list_research_notes(self, entity_type: str | None = None, entity_id: str | None = None) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            query = "SELECT * FROM research_notes"
            params: list[Any] = []
            if entity_type and entity_id:
                query += " WHERE entity_type = ? AND entity_id = ?"
                params = [entity_type, entity_id]
            query += " ORDER BY updated_at DESC"
            rows = conn.execute(query, tuple(params)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def add_research_note(self, staff_id: str, entity_type: str, entity_id: str, title: str, content: str, tags: str | None = None) -> dict[str, Any]:
        conn = self._conn()
        nid = _new_id()
        now = _utcnow()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO research_notes (id, staff_id, entity_type, entity_id, title, content, tags, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (nid, staff_id, entity_type, entity_id, title, content, tags, now, now),
                )
            return {
                "id": nid, "staff_id": staff_id, "entity_type": entity_type,
                "entity_id": entity_id, "title": title, "content": content,
                "tags": tags, "created_at": now, "updated_at": now
            }
        finally:
            conn.close()

    # --- Staff ---

    def list_staff(self) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            rows = conn.execute(
                "SELECT id, name, email, mobile, role, status, is_staff, pages FROM customers "
                "WHERE is_staff = 1 OR role IN ('admin','analyst','rm','operations','read_only','compliance') ORDER BY name ASC"
            ).fetchall()
            return [{**dict(r), "pages": json.loads(r["pages"] or "[]")} for r in rows]
        finally:
            conn.close()

    # --- Operations filings register ---

    _FILING_COLS = "id, created_at, form_title, form_url, household_id, client_name, folio, filled_by_id, filled_by_name, status"

    def add_filing(self, *, form_title: str, form_url: str | None, household_id: str | None, client_name: str | None,
                   folio: str | None, staff_id: str | None, staff_name: str | None, pdf: bytes) -> dict[str, Any]:
        conn = self._conn()
        fid = _new_id()
        try:
            with conn:
                conn.execute(
                    "INSERT INTO operations_filings (id, created_at, form_title, form_url, household_id, client_name, folio, filled_by_id, filled_by_name, status, pdf) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)",
                    (fid, _utcnow(), form_title, form_url, household_id, client_name, folio, staff_id, staff_name, pdf),
                )
        finally:
            conn.close()
        return self.get_filing(fid) or {}

    def list_filings(self, limit: int = 200) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            rows = conn.execute(f"SELECT {self._FILING_COLS} FROM operations_filings ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def get_filing(self, filing_id: str) -> dict[str, Any] | None:
        conn = self._conn()
        try:
            row = conn.execute(f"SELECT {self._FILING_COLS} FROM operations_filings WHERE id = ?", (filing_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_filing_pdf(self, filing_id: str) -> bytes | None:
        conn = self._conn()
        try:
            row = conn.execute("SELECT pdf FROM operations_filings WHERE id = ?", (filing_id,)).fetchone()
            return bytes(row["pdf"]) if row and row["pdf"] is not None else None
        finally:
            conn.close()

    def email_opted_out(self, customer_id: str) -> bool:
        conn = self._conn()
        try:
            return conn.execute("SELECT 1 FROM email_optouts WHERE customer_id = ?", (customer_id,)).fetchone() is not None
        finally:
            conn.close()

    def set_email_optout(self, customer_id: str, opted_out: bool, source: str) -> None:
        conn = self._conn()
        try:
            with conn:
                if opted_out:
                    conn.execute("INSERT OR IGNORE INTO email_optouts (customer_id, created_at, source) VALUES (?, ?, ?)",
                                 (customer_id, datetime.now(UTC).isoformat(), source))
                else:
                    conn.execute("DELETE FROM email_optouts WHERE customer_id = ?", (customer_id,))
        finally:
            conn.close()

    def set_filing_status(self, filing_id: str, status: int) -> None:
        conn = self._conn()
        try:
            with conn:
                conn.execute("UPDATE operations_filings SET status = ? WHERE id = ?", (status, filing_id))
        finally:
            conn.close()

    def delete_filing(self, filing_id: str) -> None:
        conn = self._conn()
        try:
            with conn:
                conn.execute("DELETE FROM operations_filings WHERE id = ?", (filing_id,))
        finally:
            conn.close()

    # --- Audit Events ---

    def log_audit(self, staff_id: str | None, action: str, target_type: str, target_id: str | None = None, details: dict[str, Any] | None = None, ip_address: str | None = None) -> None:
        conn = self._conn()
        now = _utcnow()
        try:
            with conn:
                conn.execute(
                    "INSERT INTO audit_events (id, staff_id, action, target_type, target_id, details_json, ip_address, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (_new_id(), staff_id, action, target_type, target_id, json.dumps(details or {}), ip_address, now),
                )
        finally:
            conn.close()

    def list_audit_events(self, limit: int = 50) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            rows = conn.execute("SELECT * FROM audit_events ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # --- Daily briefings ---

    def upsert_briefing(self, brief_date: str, payload: dict[str, Any], version: int = 1) -> None:
        """Idempotent upsert keyed by ``brief_date`` (one row per IST date)."""
        conn = self._conn()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO briefings (brief_date, generated_at, version, payload_json)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(brief_date) DO UPDATE SET
                        generated_at = excluded.generated_at,
                        version = excluded.version,
                        payload_json = excluded.payload_json
                    """,
                    (brief_date, payload.get("generated_at") or _utcnow(), version, json.dumps(payload)),
                )
        finally:
            conn.close()

    def _briefing_row(self, row: Any) -> dict[str, Any] | None:
        if row is None:
            return None
        d = dict(row)
        try:
            payload = json.loads(d.get("payload_json") or "{}")
        except (TypeError, ValueError):
            payload = {}
        return {
            "brief_date": d.get("brief_date"),
            "generated_at": d.get("generated_at"),
            "version": d.get("version"),
            "payload": payload,
        }

    def get_briefing_by_date(self, brief_date: str) -> dict[str, Any] | None:
        conn = self._conn()
        try:
            row = conn.execute("SELECT * FROM briefings WHERE brief_date = ?", (brief_date,)).fetchone()
            return self._briefing_row(row)
        finally:
            conn.close()

    def get_latest_briefing(self) -> dict[str, Any] | None:
        conn = self._conn()
        try:
            row = conn.execute("SELECT * FROM briefings ORDER BY brief_date DESC LIMIT 1").fetchone()
            return self._briefing_row(row)
        finally:
            conn.close()

    def list_briefing_dates(self, limit: int = 30) -> list[str]:
        conn = self._conn()
        try:
            rows = conn.execute(
                "SELECT brief_date FROM briefings ORDER BY brief_date DESC LIMIT ?", (limit,)
            ).fetchall()
            return [r["brief_date"] for r in rows]
        finally:
            conn.close()

    # --- Briefing data helpers ---

    def list_scheme_navs(self, plan: str | None = "Regular") -> list[dict[str, Any]]:
        """Latest NAV per scheme, optionally restricted to one plan."""
        conn = self._conn()
        try:
            query = "SELECT scheme_code, scheme_name, amc, category, plan, scheme_option, isin, latest_nav, nav_date FROM mf_schemes"
            params: list[Any] = []
            if plan:
                query += " WHERE plan = ?"
                params.append(plan)
            rows = conn.execute(query, tuple(params)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def list_mf_ter(self) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            rows = conn.execute(
                "SELECT base_key, scheme_name, regular_ter_pct, direct_ter_pct, as_of FROM mf_ter"
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def list_screening_quartiles(self) -> list[dict[str, Any]]:
        conn = self._conn()
        try:
            rows = conn.execute(
                "SELECT scheme_code, scheme_name, cat, quartile_2y, as_of FROM mf_screening_metrics"
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

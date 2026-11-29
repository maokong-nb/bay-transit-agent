"""Sandboxed Read-Only NL2SQL engine over BayTransit stations & scheduled services."""
from __future__ import annotations

import re
import sqlite3
from typing import Any

from transit.planner import Timetable

_FORBIDDEN_SQL = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|CREATE|REPLACE|ATTACH|DETACH|PRAGMA|VACUUM)\b",
    re.IGNORECASE,
)


def _validate_readonly_sql(sql: str) -> None:
    cleaned = sql.strip()
    if ";" in cleaned.rstrip(";"):
        raise ValueError("拦截多语句 SQL 注入风险")
    if not cleaned.upper().startswith("SELECT "):
        raise ValueError("只读护栏仅允许 SELECT 查询")
    if _FORBIDDEN_SQL.search(cleaned):
        raise ValueError("检测到高危写操作/DDL 关键字，已被只读护栏拦截")


def run_transit_nl2sql(query: str, board: Timetable) -> dict[str, Any]:
    """Translate a natural-language timetable question into read-only SQLite SQL and execute it."""
    q = query.strip()
    if _FORBIDDEN_SQL.search(q) or "删" in q or "DROP" in q.upper():
        return {
            "blocked": True,
            "read_only_verified": True,
            "sql": "",
            "safety_reason": "只读 NL2SQL 护栏已拦截写入/删表意图（仅允许 SELECT 查询）。",
            "columns": [],
            "rows": [],
            "row_count": 0,
        }

    conn = sqlite3.connect(":memory:")
    try:
        conn.execute(
            "CREATE TABLE stations (code TEXT PRIMARY KEY, name TEXT, city TEXT, min_transfer_min INT)"
        )
        conn.execute(
            "CREATE TABLE services (id TEXT PRIMARY KEY, mode TEXT, origin TEXT, destination TEXT, depart TEXT, arrive TEXT, fare_cny INT)"
        )
        conn.executemany(
            "INSERT OR IGNORE INTO stations VALUES (?, ?, ?, ?)",
            [
                (code, s["name"], s["city"], int(s["min_transfer_min"]))
                for code, s in board.stations.items()
            ],
        )
        conn.executemany(
            "INSERT INTO services VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                (s.id, s.mode, s.origin, s.destination, s.depart, s.arrive, int(s.fare))
                for s in board.by_id.values()
            ],
        )

        fare_match = re.search(r"(\d+)\s*元", q)
        if "统计" in q or "各方式" in q or "多少班" in q:
            sql = "SELECT mode, COUNT(*) AS service_count, MIN(fare_cny) AS min_fare, MAX(fare_cny) AS max_fare FROM services GROUP BY mode ORDER BY service_count DESC"
        elif "高铁" in q:
            sql = "SELECT id, origin, destination, depart, arrive, fare_cny FROM services WHERE mode = '高铁' ORDER BY depart ASC LIMIT 12"
        elif "站点" in q or "枢纽" in q:
            sql = "SELECT code, name, city, min_transfer_min FROM stations ORDER BY city, name"
        elif fare_match:
            max_f = int(fare_match.group(1))
            sql = f"SELECT id, mode, origin, destination, depart, arrive, fare_cny FROM services WHERE fare_cny <= {max_f} ORDER BY fare_cny ASC LIMIT 12"
        else:
            sql = "SELECT id, mode, origin, destination, depart, arrive, fare_cny FROM services ORDER BY fare_cny ASC LIMIT 10"

        _validate_readonly_sql(sql)
        cur = conn.execute(sql)
        cols = [d[0] for d in cur.description]
        rows = [list(r) for r in cur.fetchall()]
        return {
            "blocked": False,
            "read_only_verified": True,
            "query": q,
            "sql": sql,
            "columns": cols,
            "rows": rows,
            "row_count": len(rows),
        }
    finally:
        conn.close()

"""Lightweight SQLite persistence for local nail scan history."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List

DB_PATH = Path(__file__).resolve().parent.parent / "nailscope_history.db"


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                label TEXT NOT NULL,
                triage_level TEXT NOT NULL,
                top_pattern TEXT NOT NULL,
                top_score INTEGER NOT NULL,
                quality_score INTEGER NOT NULL,
                engine_mode TEXT NOT NULL,
                dominant_hex TEXT NOT NULL,
                thumbnail_image TEXT NOT NULL,
                biomarkers_json TEXT NOT NULL,
                summary_text TEXT NOT NULL
            )
            """
        )
        conn.commit()


def save_scan(record: Dict[str, Any]) -> int:
    with _get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO scans (
                created_at, label, triage_level, top_pattern, top_score,
                quality_score, engine_mode, dominant_hex, thumbnail_image,
                biomarkers_json, summary_text
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["created_at"],
                record["label"],
                record["triage_level"],
                record["top_pattern"],
                record["top_score"],
                record["quality_score"],
                record["engine_mode"],
                record["dominant_hex"],
                record["thumbnail_image"],
                json.dumps(record["biomarkers"]),
                record["summary_text"],
            ),
        )
        conn.commit()
        return int(cur.lastrowid)


def list_scans(limit: int = 30) -> List[Dict[str, Any]]:
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM scans ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["biomarkers"] = json.loads(item.pop("biomarkers_json"))
        result.append(item)
    return result


def delete_scan(scan_id: int) -> bool:
    with _get_conn() as conn:
        cur = conn.execute("DELETE FROM scans WHERE id = ?", (scan_id,))
        conn.commit()
        return cur.rowcount > 0

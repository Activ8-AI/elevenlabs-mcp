from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

LEDGER_TABLE_SCHEMA = """
CREATE TABLE IF NOT EXISTS ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    payload TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
"""


class SQLStore:
    """Tiny SQLite helper used across custody and telemetry modules."""

    def __init__(self, db_path: str = "custody/ledger.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_schema()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _ensure_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(LEDGER_TABLE_SCHEMA)
            conn.commit()

    def insert_event(self, event_type: str, payload: Dict[str, Any]) -> int:
        serialized = json.dumps(payload, sort_keys=True)
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO ledger (event_type, payload) VALUES (?, ?)",
                (event_type, serialized),
            )
            conn.commit()
            return cursor.lastrowid

    def fetch_events(
        self, event_type: Optional[str] = None, limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        query = "SELECT id, event_type, payload, created_at FROM ledger"
        params: List[Any] = []
        if event_type:
            query += " WHERE event_type = ?"
            params.append(event_type)
        query += " ORDER BY id DESC"
        if limit:
            query += " LIMIT ?"
            params.append(limit)

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()

        return [
            {
                "id": row[0],
                "event_type": row[1],
                "payload": json.loads(row[2]),
                "created_at": row[3],
            }
            for row in rows
        ]

    def count_events(self, event_type: Optional[str] = None) -> int:
        query = "SELECT COUNT(1) FROM ledger"
        params: List[Any] = []
        if event_type:
            query += " WHERE event_type = ?"
            params.append(event_type)

        with self._connect() as conn:
            result = conn.execute(query, params).fetchone()

        return int(result[0]) if result else 0

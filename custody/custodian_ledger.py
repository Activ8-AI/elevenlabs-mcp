from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from memory.sql_store.sql_store import SQLStore

CONFIG_PATH = Path("configs/global_config.yaml")


def load_global_config() -> Dict[str, Any]:
    if not CONFIG_PATH.exists():
        return {}
    try:
        return json.loads(CONFIG_PATH.read_text())
    except json.JSONDecodeError as exc:  # pragma: no cover - sanity guard
        raise RuntimeError(
            f"configs/global_config.yaml is not valid JSON/YAML: {exc}"
        ) from exc


class CustodianLedger:
    """Central ledger used to persist high-level orchestration events."""

    def __init__(self, db_path: Optional[str] = None) -> None:
        config = load_global_config()
        resolved_path = db_path or config.get("database", {}).get(
            "path", "custody/ledger.db"
        )
        self._store = SQLStore(resolved_path)

    def record_event(self, event_type: str, payload: Dict[str, Any]) -> int:
        return self._store.insert_event(event_type, payload)

    def recent_events(
        self, event_type: Optional[str] = None, limit: Optional[int] = 10
    ) -> List[Dict[str, Any]]:
        return self._store.fetch_events(event_type=event_type, limit=limit)

    def count(self, event_type: Optional[str] = None) -> int:
        return self._store.count_events(event_type=event_type)

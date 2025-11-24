from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict

from custody.custodian_ledger import CustodianLedger

_LEDGER = CustodianLedger()


def emit_heartbeat(status: str = "ok") -> Dict[str, str]:
    """Persist a heartbeat event and return the payload for external callers."""
    payload = {
        "status": status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    _LEDGER.record_event("HEARTBEAT", payload)
    return payload

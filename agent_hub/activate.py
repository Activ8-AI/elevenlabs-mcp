from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict


def activate_agent(agent_name: str = "default", objective: str = "stabilize-loop") -> Dict[str, str]:
    """Stub agent activation hook."""
    return {
        "agent": agent_name,
        "objective": objective,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "noop",
    }

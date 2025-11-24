from __future__ import annotations

import time
from typing import Optional

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from agent_hub.activate import activate_agent
from custody.custodian_ledger import CustodianLedger


def run_autonomy_loop(iterations: int = 3, sleep_seconds: float = 0.2) -> None:
    ledger = CustodianLedger()
    print(f"Starting autonomy loop for {iterations} iterations ...")
    for i in range(iterations):
        agent_state = activate_agent(objective=f"iteration-{i}")
        payload = {
            "iteration": i,
            "agent_state": agent_state,
        }
        ledger.record_event("AUTONOMY_LOOP", payload)
        print(f"[AUTONOMY_LOOP] iteration={i} state={agent_state['status']}")
        time.sleep(sleep_seconds)
    print("Autonomy loop complete.")


def main(iterations: Optional[int] = None) -> None:
    run_autonomy_loop(iterations=iterations or 3)


if __name__ == "__main__":
    main()

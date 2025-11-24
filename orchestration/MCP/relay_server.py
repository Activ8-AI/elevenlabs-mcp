from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from custody.custodian_ledger import CustodianLedger
from telemetry.emit_heartbeat import emit_heartbeat

app = FastAPI(title="MCP Relay Server", version="0.1.0")
_ledger = CustodianLedger()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "ledger_events": _ledger.count()}


@app.get("/heartbeat")
def heartbeat() -> dict:
    payload = emit_heartbeat()
    return {"heartbeat": payload}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("orchestration.MCP.relay_server:app", host="0.0.0.0", port=8000)

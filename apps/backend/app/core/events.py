import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict


class EventName(str, Enum):
    SIMULATION_REQUESTED = "simulation.requested"
    SIMULATION_PROCESSING = "simulation.processing"
    SIMULATION_COMPLETED = "simulation.completed"
    SIMULATION_FAILED = "simulation.failed"
    EXPORT_REQUESTED = "export.requested"
    EXPORT_COMPLETED = "export.completed"
    AUDIT_EVENT_RECORDED = "audit.event.recorded"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def build_event_payload(**values: Any) -> Dict[str, Any]:
    payload = {
        "event_id": str(uuid.uuid4()),
        "timestamp": utc_now_iso(),
        "event_version": 1,
    }
    payload.update(values)
    return payload

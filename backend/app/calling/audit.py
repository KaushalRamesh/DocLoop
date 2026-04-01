"""
DPDP-compliant audit logging for browser voice session outcomes.
"""

from __future__ import annotations

import json
import os
from datetime import timezone
from pathlib import Path

from .models import AuditLogEntry

AUDIT_FILE = os.getenv("CALL_AUDIT_LOG_FILE", "logs/call_audit.log")


async def log_session_result(entry: AuditLogEntry) -> None:
    """
    Persist an audit-safe JSONL record.
    The full transcript text is intentionally never written to disk.
    """
    payload = {
        "session_id": entry.session_id,
        "timestamp": entry.timestamp.astimezone(timezone.utc).isoformat(),
        "patient_name": entry.patient_name,
        "urgency": entry.urgency,
        "duration_seconds": entry.duration_seconds,
        "transcript_length": entry.transcript_length,
        "completed": entry.completed,
        "source": entry.source,
    }

    path = Path(AUDIT_FILE)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")

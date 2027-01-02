from __future__ import annotations

import json
import time
from pathlib import Path

TURN_IS_OVER_STATUSES = frozenset({"idle", "shell"})
STATUS_WHILE_THE_RECORD_IS_BEING_WRITTEN = "busy"
SECONDS_BETWEEN_LOOKS = 0.25


def process_of_claude(status_records: list[dict]) -> int | None:
    for record in status_records:
        if not record.get("id") and record.get("app") == "claude-code":
            process_identifier = (record.get("owner") or {}).get("pid")
            return process_identifier if _status(process_identifier) else None
    return None


def wait_until_turn_is(
    *, over: bool, process_identifier: int, deadline_seconds: float
) -> bool:
    deadline = time.monotonic() + deadline_seconds
    while time.monotonic() < deadline:
        status = _status(process_identifier)
        if status is None:
            return False
        if (status in TURN_IS_OVER_STATUSES) is over:
            return True
        time.sleep(SECONDS_BETWEEN_LOOKS)
    return False


def _status(process_identifier: int | None) -> str | None:
    path = Path.home() / ".claude" / "sessions" / f"{process_identifier}.json"
    try:
        return json.loads(path.read_text()).get("status")
    except FileNotFoundError:
        return None
    except ValueError:
        return STATUS_WHILE_THE_RECORD_IS_BEING_WRITTEN

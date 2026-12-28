from __future__ import annotations

import json
import os
import time
from datetime import datetime

RESUMPTION_CHECK_SECONDS = 15
TURN_ENTRY_TYPES = ("user", "assistant")
TRANSCRIPT_TAIL_BYTES = 262144


def session_resumed_since(transcript_path: str, stopped_at: datetime) -> bool:
    try:
        with open(transcript_path, "rb") as transcript:
            size = transcript.seek(0, os.SEEK_END)
            transcript.seek(max(size - TRANSCRIPT_TAIL_BYTES, 0))
            lines = transcript.read().splitlines()
    except OSError:
        return True
    for line in reversed(lines):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if entry.get("type") in TURN_ENTRY_TYPES and entry.get("timestamp"):
            written_at = datetime.fromisoformat(entry["timestamp"])
            return written_at > stopped_at
    return True


def stayed_idle_for(seconds: int, transcript_path: str, stopped_at: datetime) -> bool:
    harness_process_id = os.getppid()
    window_end = time.monotonic() + seconds
    while time.monotonic() < window_end:
        time.sleep(RESUMPTION_CHECK_SECONDS)
        if os.getppid() != harness_process_id:
            return False
        if session_resumed_since(transcript_path, stopped_at):
            return False
    return True

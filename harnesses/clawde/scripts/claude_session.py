import json
import os
from datetime import datetime
from pathlib import Path

CLAUDE_DIRECTORY = Path.home() / ".claude"
TURN_IS_RUNNING_STATUSES = frozenset({"busy"})
TURN_IS_OVER_STATUSES = frozenset({"idle", "shell"})
CLOCK_TOLERANCE_SECONDS = 2.0


def read_claude_session_record(
    process_identifier: int | None, working_directory: str | None
) -> dict:
    if process_identifier is None:
        return {}
    sessions_directory = CLAUDE_DIRECTORY / "sessions"
    return _read_record(
        sessions_directory / f"{process_identifier}.json"
    ) or _only_session_working_in(sessions_directory, working_directory)


def _only_session_working_in(
    sessions_directory: Path, working_directory: str | None
) -> dict:
    records = [
        record
        for record in map(_read_record, sessions_directory.glob("*.json"))
        if working_directory
        and record.get("cwd") == working_directory
        and record.get("entrypoint") == "cli"
        and _is_running(record.get("pid"))
    ]
    return records[0] if len(records) == 1 else {}


def _read_record(path: Path) -> dict:
    try:
        record = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    return record if isinstance(record, dict) else {}


def _is_running(process_identifier) -> bool:
    try:
        os.kill(process_identifier, 0)
    except (OSError, TypeError):
        return False
    return True


def turn_is_over(record: dict) -> bool:
    return record.get("status") in TURN_IS_OVER_STATUSES


def turn_ended_at_epoch_seconds(record: dict) -> float | None:
    updated_at_milliseconds = record.get("statusUpdatedAt")
    if not turn_is_over(record) or not updated_at_milliseconds:
        return None
    return updated_at_milliseconds / 1000


def a_prompt_was_taken_since(earlier: dict, now: dict) -> bool:
    return now.get("status") in TURN_IS_RUNNING_STATUSES or (
        now.get("promptedAt") or 0
    ) > (earlier.get("promptedAt") or 0)


def prompts_since(session_identifier: str, since_epoch_seconds: float) -> str | None:
    transcript_path = next(
        (CLAUDE_DIRECTORY / "projects").glob(f"*/{session_identifier}.jsonl"), None
    )
    if transcript_path is None:
        return None
    try:
        with transcript_path.open("rb") as transcript:
            prompts = [
                prompt
                for line in transcript
                for prompt in _prompts_in(line, since_epoch_seconds)
            ]
    except OSError:
        return None
    return "\n".join(map(without_spacing, prompts))


def without_spacing(text: str) -> str:
    return "".join(text.split())


def _prompts_in(line: bytes, since_epoch_seconds: float) -> list[str]:
    if b'"user"' not in line and b'"enqueue"' not in line:
        return []
    try:
        entry = json.loads(line)
        written_at = datetime.fromisoformat(entry["timestamp"]).timestamp()
    except (ValueError, KeyError, TypeError):
        return []
    if written_at < since_epoch_seconds - CLOCK_TOLERANCE_SECONDS:
        return []
    if entry.get("type") == "queue-operation":
        content = entry.get("content")
    elif entry.get("type") == "user":
        content = (entry.get("message") or {}).get("content")
    else:
        return []
    if isinstance(content, str):
        return [content]
    return [
        part["text"]
        for part in content or []
        if isinstance(part, dict) and part.get("type") == "text"
    ]

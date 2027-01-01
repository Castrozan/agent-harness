from __future__ import annotations

import json
import re
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

TRANSCRIPTS_DIRECTORY = Path.home() / ".claude" / "projects"
PROBE_PROJECT_MARKERS = ("-private-tmp", "scratchpad")
HUMAN_PROMPT_SOURCES = ("typed", "queued", "suggestion_accepted")
MESSAGE_END_CHARACTERS = 1100
SCANNING_PROCESSES = 4
STEP_VERBS = (
    "open|click|press|paste|type|toggle|turn on|turn off|enable|allow|grant|switch|try|"
    "test|check|run|drag|select|restart|relaunch|quit|reload|log ?in|sign ?in|look|"
    "confirm|verify|tell me|go to|install|approve|unlock|hold|say|speak|record|connect|"
    "plug|scan|tap|send|copy|add|create|delete|close|focus|hover|scroll|watch|listen"
)
MAY_LEAVE_WORK = re.compile(
    r"(?:^|[.:;!?*>\-\n]\s*|\b(?:you|please|then|and|to|just|now|first|next|could|can)\s+)"
    rf"(?:\*\*)?(?:{STEP_VERBS})\b"
    r"|\byour (?:turn|side|hand|part|eyes?|click)|only you|needs? you\b|from you\b"
    r"|by hand|manually|(?:haven't|didn't) (?:test|tried|try|check|done|verif)"
    r"|(?:couldn't|could not|can't|cannot) (?:test|try|check|verify|see|click|open|do|reach)"
    r"|not (?:tested|verified|checked)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class FinishedTurn:
    session: str
    ended_at: str
    message: str
    reply: str | None

    @property
    def identifier(self) -> str:
        return f"{self.session} {self.ended_at}"

    @property
    def may_leave_work(self) -> bool:
        return bool(MAY_LEAVE_WORK.search(self.message[-MESSAGE_END_CHARACTERS:]))


def _records(transcript: Path) -> Iterator[dict]:
    with transcript.open(errors="ignore") as lines:
        for line in lines:
            spoken = '"type":"assistant"' in line
            if not spoken and ('"type":"user"' not in line or '"tool_result"' in line):
                continue
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if not record.get("isSidechain") and not record.get("isMeta"):
                yield record


def _text(record: dict) -> str:
    content = (record.get("message") or {}).get("content") or []
    if isinstance(content, str):
        return content
    return "\n".join(
        part["text"]
        for part in content
        if isinstance(part, dict) and part.get("type") == "text"
    )


def _from_a_human(record: dict) -> bool:
    origin = record.get("origin") or {}
    return (
        origin.get("kind") == "human"
        or bool(origin.get("asUser"))
        or record.get("promptSource") in HUMAN_PROMPT_SOURCES
    )


def _turns_lucas_read(transcript: Path) -> list[FinishedTurn]:
    turns, last_words, talked_with_lucas = [], None, False
    for record in _records(transcript):
        text = _text(record)
        if not text.strip():
            continue
        if record["type"] == "assistant":
            last_words = (record["timestamp"], text)
            continue
        if record.get("entrypoint") != "cli":
            return []
        if _from_a_human(record):
            talked_with_lucas = True
            if last_words:
                turns.append(FinishedTurn(transcript.stem, *last_words, text))
        last_words = None
    if last_words:
        turns.append(FinishedTurn(transcript.stem, *last_words, None))
    return turns if talked_with_lucas else []


def turns_lucas_read_since(start: datetime) -> list[FinishedTurn]:
    transcripts = [
        transcript
        for transcript in TRANSCRIPTS_DIRECTORY.glob("*/*.jsonl")
        if transcript.stat().st_mtime >= start.timestamp()
        and not any(marker in transcript.parent.name for marker in PROBE_PROJECT_MARKERS)
    ]
    with ProcessPoolExecutor(SCANNING_PROCESSES) as processes:
        turns = [
            turn
            for found in processes.map(_turns_lucas_read, transcripts, chunksize=8)
            for turn in found
        ]
    return sorted(
        (
            turn
            for turn in turns
            if datetime.fromisoformat(turn.ended_at) >= start
        ),
        key=lambda turn: turn.ended_at,
    )

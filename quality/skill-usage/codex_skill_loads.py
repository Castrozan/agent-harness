from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote

from skill_file_reads import skills_read_by_command
from skill_load import SkillLoad, parsed_timestamp
from transcript_search import matching_records

COMMAND_PATTERNS = (r'"type":"CommandExecution".*SKILL\.md',)


def codex_skill_loads(
    sessions_directory: Path, since: datetime
) -> Iterator[SkillLoad]:
    seen: set[str] = set()
    for _, record in matching_records(sessions_directory, since, COMMAND_PATTERNS):
        payload = record.get("payload") or {}
        item = payload.get("item") or {}
        timestamp = parsed_timestamp(record.get("timestamp"))
        if (
            payload.get("type") != "item_completed"
            or item.get("type") != "CommandExecution"
            or timestamp is None
            or timestamp < since
            or item.get("id") in seen
        ):
            continue
        seen.add(item.get("id"))
        command = (item.get("command") or [""])[-1]
        directory = unquote(str(item.get("cwd") or "/").removeprefix("file://"))
        for skill in skills_read_by_command(command, directory):
            yield SkillLoad(
                skill, "opened", str(payload.get("thread_id", "")), timestamp, None
            )

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

from skill_file_reads import (
    absolute_path,
    installed_skill_name,
    skills_read_by_command,
)
from skill_load import SkillLoad, catalogue_skill_name

TOOL_CALLS = """
    SELECT part.session_id, part.time_created, part.data, session.directory
    FROM session_part AS part
    JOIN session_v2 AS session ON session.id = part.session_id
    WHERE part.type = 'tool' AND part.time_created >= ?
"""


def tool_call_loads(call: dict, directory: str) -> list[tuple[str, str]]:
    tool_input = (call.get("state") or {}).get("input")
    if not isinstance(tool_input, dict):
        return []
    match call.get("name"):
        case "skill":
            invoked_name = tool_input.get("id") or tool_input.get("name") or ""
            skill = catalogue_skill_name(str(invoked_name))
            return [("agent", skill)] if skill else []
        case "read":
            path = tool_input.get("filePath") or tool_input.get("path") or ""
            skill = installed_skill_name(absolute_path(str(path), directory))
            return [("opened", skill)] if skill else []
        case "shell" | "bash":
            return [
                ("opened", skill)
                for skill in skills_read_by_command(
                    str(tool_input.get("command", "")),
                    str(tool_input.get("workdir") or directory),
                )
            ]
    return []


def opencode_skill_loads(database: Path, since: datetime) -> Iterator[SkillLoad]:
    if not database.is_file():
        return
    with closing(sqlite3.connect(f"{database.as_uri()}?mode=ro", uri=True)) as store:
        for session, created, data, directory in store.execute(
            TOOL_CALLS, (int(since.timestamp() * 1000),)
        ):
            for channel, skill in tool_call_loads(json.loads(data), directory):
                yield SkillLoad(
                    skill,
                    channel,
                    session,
                    datetime.fromtimestamp(created / 1000, UTC),
                    None,
                )

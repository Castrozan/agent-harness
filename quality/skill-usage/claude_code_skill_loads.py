from __future__ import annotations

import re
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

from skill_file_reads import installed_skill_name, skills_read_by_command
from skill_load import SkillLoad, catalogue_skill_name, parsed_timestamp
from transcript_search import matching_records

LOAD_PATTERNS = (
    r'"name":"Skill"',
    r'"type":"tool_use".*SKILL\.md',
    r"<command-name>",
)
PROMPT_PATTERN = r'"role":"user","content":'
COMMAND_NAME = re.compile(r"<command-name>(/?)([^<]+)</command-name>")
PROMPT_EXCERPT_CHARACTERS = 240


def content_blocks(record: dict) -> list:
    content = (record.get("message") or {}).get("content")
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return content if isinstance(content, list) else []


def blocks_of_type(blocks: list, block_type: str) -> list[dict]:
    return [
        block
        for block in blocks
        if isinstance(block, dict) and block.get("type") == block_type
    ]


def typed_or_pinned_loads(record: dict) -> list[tuple[str, str, str]]:
    return [
        (
            f"{record.get('uuid')}:{position}",
            "typed" if slash else "pinned",
            invoked_name,
        )
        for block in blocks_of_type(content_blocks(record), "text")
        for position, (slash, invoked_name) in enumerate(
            COMMAND_NAME.findall(block.get("text", ""))
        )
    ]


def tool_use_loads(block: dict, directory: str) -> list[tuple[str, str]]:
    tool_input = block.get("input") or {}
    match block.get("name"):
        case "Skill":
            return [("agent", str(tool_input.get("skill", "")))]
        case "Read":
            skill = installed_skill_name(str(tool_input.get("file_path", "")))
            return [("opened", skill)] if skill else []
        case "Bash":
            command = str(tool_input.get("command", ""))
            return [
                ("opened", skill)
                for skill in skills_read_by_command(command, directory)
            ]
    return []


def agent_loads(record: dict) -> list[tuple[str, str, str]]:
    directory = record.get("cwd") or "/"
    return [
        (f"{block.get('id')}:{skill}", channel, skill)
        for block in blocks_of_type(content_blocks(record), "tool_use")
        for channel, skill in tool_use_loads(block, directory)
    ]


def record_loads(record: dict) -> list[tuple[str, str, str]]:
    match record.get("type"):
        case "user":
            return typed_or_pinned_loads(record)
        case "assistant":
            return agent_loads(record)
    return []


def is_human_turn(record: dict) -> bool:
    return (
        record.get("type") == "user"
        and not record.get("isMeta")
        and not record.get("isSidechain")
        and not blocks_of_type(content_blocks(record), "tool_result")
    )


def human_prompt(record: dict) -> str | None:
    if not is_human_turn(record):
        return None
    texts = [
        block.get("text", "")
        for block in blocks_of_type(content_blocks(record), "text")
    ]
    prompt = " ".join(" ".join(texts).split())
    if prompt.startswith("<"):
        return None
    return prompt[:PROMPT_EXCERPT_CHARACTERS] or None


def claude_code_skill_loads(
    projects_directory: Path, since: datetime, with_prompts: bool = False
) -> Iterator[SkillLoad]:
    patterns = (*LOAD_PATTERNS, PROMPT_PATTERN) if with_prompts else LOAD_PATTERNS
    seen: set[str] = set()
    current_transcript = latest_prompt = None
    for transcript, record in matching_records(projects_directory, since, patterns):
        if transcript != current_transcript:
            current_transcript, latest_prompt = transcript, None
        latest_prompt = human_prompt(record) or latest_prompt
        timestamp = parsed_timestamp(record.get("timestamp"))
        if timestamp is None or timestamp < since:
            continue
        for identifier, channel, invoked_name in record_loads(record):
            skill = catalogue_skill_name(invoked_name)
            if skill and identifier not in seen:
                seen.add(identifier)
                yield SkillLoad(
                    skill,
                    channel,
                    str(record.get("sessionId", "")),
                    timestamp,
                    latest_prompt,
                )

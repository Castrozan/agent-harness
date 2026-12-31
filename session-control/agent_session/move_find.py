from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .codex_command_line import codex_session_identifier_from_command_words
from .move_place import MoveFailed, Place

CLAUDE_LONGEST_PROJECT_NAME = 200
SESSION_OPTIONS = ("--resume", "--session", "--session-id", "-r", "-s")


@dataclass
class Conversation:
    program: str
    identifier: str
    transcript: Path | None = None
    files: list[Path] = field(default_factory=list)
    temporary: list[Path] = field(default_factory=list)


def identifier_in(program: str, command: list[str]) -> str:
    if program == "codex":
        identifier = codex_session_identifier_from_command_words(command)
    else:
        identifier = next(
            (
                following
                for word, following in zip(command, command[1:])
                if word in SESSION_OPTIONS
            ),
            None,
        )
    if not identifier:
        raise MoveFailed("Rex's resume command for this pane names no session")
    return identifier


def claude_project_name(directory: str) -> str:
    name = re.sub(r"[^A-Za-z0-9]", "-", directory)
    if len(name) > CLAUDE_LONGEST_PROJECT_NAME:
        raise MoveFailed(f"{directory} is too long for a Claude Code project folder")
    return name


def pi_project_name(directory: str) -> str:
    return f"--{directory.strip('/').replace('/', '-')}--"


def existing_paths(paths: list[Path]) -> list[Path]:
    return [path for path in paths if path.exists()]


def _claude_scratchpad(transcript: Path) -> Path | None:
    scratchpad = None
    with transcript.open(encoding="utf-8") as lines:
        for line in lines:
            if '"scratchpadDirectory"' not in line:
                continue
            attachment = json.loads(line).get("attachment")
            if isinstance(attachment, dict) and attachment.get("type") == "environment":
                scratchpad = attachment["snapshot"].get("scratchpadDirectory")
    return Path(scratchpad) if scratchpad else None


def _find_claude(identifier: str, directory: str, place: Place) -> Conversation:
    home = Path(place.home)
    projects = home / ".claude" / "projects"
    transcript = projects / claude_project_name(directory) / f"{identifier}.jsonl"
    if not transcript.exists():
        elsewhere = sorted(
            projects.glob(f"*/{identifier}.jsonl"),
            key=lambda path: path.stat().st_mtime,
        )
        if not elsewhere:
            raise MoveFailed(f"Claude Code has saved no transcript for {identifier}")
        transcript = elsewhere[-1]
    temporary_root = Path(place.temporary_directory())
    scratchpad = _claude_scratchpad(transcript)
    temporary = [temporary_root / transcript.parent.name / identifier]
    if scratchpad and scratchpad.is_relative_to(temporary_root):
        temporary.append(scratchpad)
    return Conversation(
        "claude",
        identifier,
        transcript,
        existing_paths(
            [
                transcript.with_suffix(""),
                home / ".claude/file-history" / identifier,
                home / ".claude/tasks" / identifier,
                home / ".local/state/wellkept" / f"{identifier}.md",
                home
                / ".local/state/agent-hooks/compaction-levels"
                / f"{identifier}.json",
            ]
        ),
        existing_paths(temporary),
    )


def _find_codex(identifier: str, place: Place) -> Conversation:
    transcript = None
    children = []
    sessions = Path(place.home) / ".codex" / "sessions"
    for rollout in sorted(sessions.rglob("rollout-*.jsonl")):
        if rollout.name.endswith(f"-{identifier}.jsonl"):
            transcript = rollout
            continue
        with rollout.open(encoding="utf-8") as lines:
            if identifier in lines.readline():
                children.append(rollout)
    if transcript is None:
        raise MoveFailed(f"Codex has saved no rollout for {identifier}")
    return Conversation("codex", identifier, transcript, children)


def _find_pi(identifier: str, place: Place) -> Conversation:
    if identifier.endswith(".jsonl"):
        return Conversation("pi", Path(identifier).stem, Path(identifier))
    sessions = Path(place.home) / ".pi/agent/sessions"
    found = sorted(sessions.glob(f"*/*_{identifier}*.jsonl"))
    if len(found) != 1:
        raise MoveFailed(f"Pi has {len(found)} saved sessions named {identifier}")
    return Conversation("pi", identifier, found[0])


def find_conversation(
    program: str, identifier: str, directory: str, place: Place
) -> Conversation:
    if program == "claude":
        return _find_claude(identifier, directory, place)
    if program == "codex":
        return _find_codex(identifier, place)
    if program == "pi":
        return _find_pi(identifier, place)
    if program == "opencode":
        return Conversation("opencode", identifier)
    raise MoveFailed(f"agent-session cannot move a {program} session")

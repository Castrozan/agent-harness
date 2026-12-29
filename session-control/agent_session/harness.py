from __future__ import annotations

import shlex
from pathlib import Path

from .codex_command_line import codex_session_identifier_from_command_words
from .processes import process_info_for

SUPPORTED_HARNESS_NAMES = frozenset({"claude", "codex", "grok", "opencode"})
MAXIMUM_ANCESTOR_HOPS = 8


def command_words(command_line: str) -> list[str]:
    try:
        return shlex.split(command_line)
    except ValueError:
        return command_line.split()


def harness_name_for_command(command_line: str) -> str | None:
    words = command_words(command_line)
    if not words:
        return None
    executable_name = Path(words[0]).name
    if executable_name in SUPPORTED_HARNESS_NAMES:
        return executable_name
    return None


def find_agent_session(
    starting_process_identifier: int,
) -> tuple[int, str, str] | None:
    process_identifier = starting_process_identifier
    for _ in range(MAXIMUM_ANCESTOR_HOPS):
        process_information = process_info_for(process_identifier)
        if process_information is None:
            return None
        parent_process_identifier, command_line = process_information
        harness_name = harness_name_for_command(command_line)
        if harness_name is not None:
            return process_identifier, harness_name, command_line
        if parent_process_identifier in {0, 1, process_identifier}:
            return None
        process_identifier = parent_process_identifier
    return None


def _session_flags(harness_name):
    if harness_name == "claude":
        return {"--resume", "--session-id", "-r"}
    if harness_name == "grok":
        return {"--resume", "--session-id", "-r", "-s"}
    if harness_name == "opencode":
        return {"--session", "-s"}
    return set()


def _valid_session_identifier(candidate):
    if not candidate.startswith("-"):
        return candidate
    return None


def _separate_session_identifier(word, next_word, session_flags):
    if word in session_flags and next_word is not None:
        return _valid_session_identifier(next_word)
    return None


def _equals_session_identifier(word, session_flags):
    for session_flag in session_flags:
        if word.startswith(f"{session_flag}="):
            candidate_session_identifier = word.removeprefix(f"{session_flag}=")
            return _valid_session_identifier(candidate_session_identifier)
    return None


def _session_identifier_for_word(word, next_word, session_flags):
    candidate = _separate_session_identifier(word, next_word, session_flags)
    if candidate is not None:
        return candidate
    candidate = _equals_session_identifier(word, session_flags)
    if candidate is not None:
        return candidate
    return None


def session_identifier_from_command(harness_name: str, command_line: str) -> str | None:
    words = command_words(command_line)
    session_flags = _session_flags(harness_name)
    for index, word in enumerate(words):
        next_word = words[index + 1] if index + 1 < len(words) else None
        candidate = _session_identifier_for_word(word, next_word, session_flags)
        if candidate is not None:
            return candidate
    if harness_name == "codex":
        return codex_session_identifier_from_command_words(words)
    return None


def resume_command_for(harness_name: str, session_identifier: str) -> list[str]:
    if harness_name == "claude":
        return ["claude", "--resume", session_identifier]
    if harness_name == "grok":
        return ["grok", "--resume", session_identifier]
    if harness_name == "codex":
        return ["codex", "resume", session_identifier]
    if harness_name == "opencode":
        return ["opencode", "--session", session_identifier]
    raise ValueError(f"unsupported harness: {harness_name}")

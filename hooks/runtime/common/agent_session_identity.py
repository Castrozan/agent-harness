from __future__ import annotations

import os

SUBAGENT_HOOK_EVENT_NAME = "SubagentStop"
CODEX_AGENT_NAME = "codex"


def belongs_to_a_subagent(hook_input: dict) -> bool:
    return (
        bool(hook_input.get("agent_id"))
        or hook_input.get("hook_event_name") == SUBAGENT_HOOK_EVENT_NAME
    )


def non_empty_string_or_none(value) -> str | None:
    return value if isinstance(value, str) and value else None


def reportable_agent_session_identifier(
    hook_input: dict, agent_name: str, agent_session_path: str | None
) -> str | None:
    hook_session_identifier = non_empty_string_or_none(hook_input.get("session_id"))
    if hook_session_identifier is None or agent_name != CODEX_AGENT_NAME:
        return hook_session_identifier
    return _reportable_codex_session_identifier(
        hook_session_identifier, agent_session_path
    )


def _reportable_codex_session_identifier(
    hook_session_identifier: str, agent_session_path: str | None
) -> str | None:
    if agent_session_path is None:
        return None
    inherited_session_identifier = non_empty_string_or_none(
        os.environ.get("CODEX_THREAD_ID")
    )
    if (
        inherited_session_identifier is not None
        and inherited_session_identifier != hook_session_identifier
    ):
        return None
    return hook_session_identifier

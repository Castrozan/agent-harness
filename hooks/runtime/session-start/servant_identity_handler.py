#!/usr/bin/env python3

from __future__ import annotations

from catalog import select_servant_for_session
from hook_dispatch import HandlerResult
from interactive_session_detection import (
    is_clawde_background_agent_session,
    is_keyboard_driven_interactive_session,
)

SESSION_ID_PAYLOAD_KEYS = ("session_id", "conversation_id", "thread_id")


def session_id_of(hook_input: dict) -> str:
    for payload_key in SESSION_ID_PAYLOAD_KEYS:
        session_id = hook_input.get(payload_key, "")
        if session_id:
            return str(session_id)
    return ""


def servant_context_line(servant: dict) -> str:
    return f"Servant: {servant['name']} - {servant['personality']}"


def servant_for_hook_input(hook_input: dict) -> dict | None:
    if is_clawde_background_agent_session():
        return None
    if not is_keyboard_driven_interactive_session():
        return None
    session_id = session_id_of(hook_input)
    if not session_id:
        return None
    return select_servant_for_session(session_id)


def handle(hook_input: dict):
    servant = servant_for_hook_input(hook_input)
    if servant is None:
        return None
    return HandlerResult(additional_context=servant_context_line(servant))

#!/usr/bin/env python3

from __future__ import annotations

from announcements import undelivered_announcements
from hook_dispatch import HandlerResult


def recipient_of(hook_input: dict) -> str:
    parts = [hook_input.get("session_id"), hook_input.get("agent_id")]
    return "-".join(str(part).replace("/", "_") for part in parts if part)


def handle(hook_input: dict):
    if not hook_input.get("session_id"):
        return None
    messages = undelivered_announcements(recipient_of(hook_input))
    if not messages:
        return None
    return HandlerResult(
        additional_context="\n\n".join(
            f"Announcement to every session on this machine, from {message['sender']}. "
            f"Apply it from here on and carry on with your work, no reply needed: {message['text']}"
            for message in messages
        )
    )

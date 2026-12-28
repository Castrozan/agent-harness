#!/usr/bin/env python3

from __future__ import annotations

import os

from hook_dispatch import CLAUDE_SURFACE, HandlerResult, requested_hook_surface
from interactive_session_detection import (
    is_clawde_background_agent_session,
    is_keyboard_driven_interactive_session,
)
from supervised_session_card import has_supervised_session
from wellkept_command import run_wellkept

PANE_ENVIRONMENT_VARIABLES = ("REX_BLOCK", "HERDR_PANE_ID")


def _may_hand_off(session_id: str) -> bool:
    return (
        is_keyboard_driven_interactive_session()
        and not is_clawde_background_agent_session()
        and any(os.environ.get(name) for name in PANE_ENVIRONMENT_VARIABLES)
        and not has_supervised_session(session_id)
    )


def handle(hook_input: dict):
    if hook_input.get("source", "") != "compact":
        return None
    surface = requested_hook_surface()
    options = ["--parts", "words"] if surface == CLAUDE_SURFACE else []
    if _may_hand_off(hook_input["session_id"]):
        options += ["--launch", f"agent-session launch --harness {surface}"]
    return HandlerResult(additional_context=run_wellkept("restore", surface, hook_input, *options))

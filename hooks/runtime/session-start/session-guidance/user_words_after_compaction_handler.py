#!/usr/bin/env python3

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from hook_dispatch import HandlerResult
from interactive_session_detection import (
    is_clawde_background_agent_session,
    is_keyboard_driven_interactive_session,
)
from supervised_session_card import session_card

AFTER_COMPACTION_SCRIPT = (
    Path.home() / ".dotfiles/agent-harness/session-decline/after-compaction.mjs"
)
SCRIPT_TIMEOUT_SECONDS = 4
PANE_ENVIRONMENT_VARIABLES = ("REX_BLOCK", "HERDR_PANE_ID")


def _may_hand_off(session_id: str) -> bool:
    return (
        is_keyboard_driven_interactive_session()
        and not is_clawde_background_agent_session()
        and any(os.environ.get(name) for name in PANE_ENVIRONMENT_VARIABLES)
        and not session_card(session_id, ("--while-running",))
    )


def handle(hook_input: dict):
    if hook_input.get("source", "") != "compact":
        return None
    session_id = hook_input["session_id"]
    completed = subprocess.run(
        ["node", str(AFTER_COMPACTION_SCRIPT)],
        input=json.dumps(
            {
                "session_id": session_id,
                "transcript_path": hook_input["transcript_path"],
                "may_hand_off": _may_hand_off(session_id),
            }
        ),
        capture_output=True,
        text=True,
        check=True,
        timeout=SCRIPT_TIMEOUT_SECONDS,
    )
    return HandlerResult(additional_context=completed.stdout)

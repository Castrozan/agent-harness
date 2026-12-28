#!/usr/bin/env python3

from __future__ import annotations

import os
from pathlib import Path

from hook_dispatch import HandlerResult, requested_hook_surface
from wellkept_command import run_wellkept


def handle(hook_input: dict):
    state_home = os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state"
    session_id = hook_input.get("session_id") or hook_input.get("sessionId") or ""
    if not session_id or not (Path(state_home) / "wellkept" / f"{session_id}.held").exists():
        return None
    return HandlerResult(additional_context=run_wellkept("deliver", requested_hook_surface(), hook_input))

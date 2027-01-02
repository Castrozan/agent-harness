from __future__ import annotations

import json
import os
import re
import sys
import time

from compaction_level import compaction_level_text
from status_line_git_state import git_state_of
from upstream_refresh import refresh_upstream_when_due

CYAN = "\033[36m"
YELLOW = "\033[33m"
GREEN = "\033[32m"
MAGENTA = "\033[35m"
BLUE = "\033[34m"
RED = "\033[31m"
DIM = "\033[2m"
RESET = "\033[0m"
SEPARATOR = f" {DIM}│{RESET} "
OUTPUT_RESERVED_TOKENS = 20000
AUTO_COMPACT_RESERVED_TOKENS = 13000


def main() -> None:
    status = json.load(sys.stdin)
    segments = [
        _git_segment(status),
        _model_segment(status),
        _context_segment(status),
        _compaction_segment(status),
        _rate_limit_segment(status),
        _servant_segment(status),
        _session_segment(status),
    ]
    sys.stdout.write(SEPARATOR.join(filter(None, segments)))


def _git_segment(status: dict) -> str:
    state = git_state_of(status.get("cwd") or os.getcwd())
    if state is None or not state["branch"]:
        return ""
    dirty = "*" if state["dirty"] else ""
    counts = ""
    if state["upstream"]:
        ahead = f"↑{state['ahead']}" if state["ahead"] else ""
        behind = f"↓{state['behind']}" if state["behind"] else ""
        counts = f" {ahead}{behind}" if ahead or behind else ""
        refresh_upstream_when_due(state["working_tree"], state["branch"])
    return f"{GREEN}{state['branch']}{dirty}{counts}{RESET}"


def _model_segment(status: dict) -> str:
    name = _field(status, "model", "display_name")
    if not name:
        return ""
    effort = _field(status, "effort", "level")
    return f"{CYAN}{' '.join(filter(None, (name, effort)))}{RESET}"


def _context_segment(status: dict) -> str:
    percentage = _field(status, "context_window", "used_percentage")
    if percentage is None:
        return ""
    used_tokens = _field(status, "context_window", "total_input_tokens")
    trigger = _auto_compact_trigger_tokens()
    if isinstance(used_tokens, int) and trigger:
        percentage = min(100, (used_tokens * 100 + trigger // 2) // trigger)
    rounded = round(percentage)
    return f"{DIM}ctx {_level_color(rounded, MAGENTA)}{rounded}%{RESET}"


def _compaction_segment(status: dict) -> str:
    if "session_level" in status:
        return status["session_level"]
    text = compaction_level_text(status)
    return f"{RED}wellkept failed{RESET}" if text is None else text


def _rate_limit_segment(status: dict) -> str:
    percentage = _field(status, "rate_limits", "five_hour", "used_percentage")
    if percentage is None:
        return ""
    rounded = round(percentage)
    remaining = _time_until(_field(status, "rate_limits", "five_hour", "resets_at"))
    return f"{DIM}lim {_level_color(rounded, GREEN)}{rounded}%{DIM}{remaining}{RESET}"


def _servant_segment(status: dict) -> str:
    session_id = status.get("session_id")
    if not session_id:
        return ""
    from catalog import select_servant_for_session

    servant = select_servant_for_session(session_id, shown=True)
    return f"{BLUE}{servant['name']}{RESET}"


def _session_segment(status: dict) -> str:
    session_id = status.get("session_id")
    return f"{DIM}{session_id}{RESET}" if session_id else ""


def _field(status: dict, *names: str):
    for name in names:
        if not isinstance(status, dict):
            return None
        status = status.get(name)
    return status


def _level_color(percentage: int, calm_color: str) -> str:
    if percentage >= 80:
        return RED
    return YELLOW if percentage >= 50 else calm_color


def _auto_compact_trigger_tokens() -> int:
    window = os.environ.get("CLAUDE_CODE_AUTO_COMPACT_WINDOW", "")
    percentage = os.environ.get("CLAUDE_AUTOCOMPACT_PCT_OVERRIDE", "")
    if not re.fullmatch("[0-9]+", window):
        return 0
    usable = int(window) - OUTPUT_RESERVED_TOKENS
    trigger = usable - AUTO_COMPACT_RESERVED_TOKENS
    if re.fullmatch("[0-9]+", percentage):
        trigger = min(trigger, usable * int(percentage) // 100)
    return max(0, trigger)


def _time_until(moment) -> str:
    if not moment:
        return ""
    seconds = int(moment) - int(time.time())
    if seconds <= 0:
        return ""
    hours, minutes = seconds // 3600, seconds % 3600 // 60
    return f" {hours}h{minutes}m" if hours else f" {minutes}m"


if __name__ == "__main__":
    main()

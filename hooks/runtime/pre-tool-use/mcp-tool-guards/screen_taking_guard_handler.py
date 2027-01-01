from __future__ import annotations

import re
import sys
from itertools import dropwhile

from hook_dispatch import HandlerResult

SECONDS_AWAY_BEFORE_THE_SCREEN_IS_FREE = 60
IDLE_LOOKUP_TIMEOUT_SECONDS = 2
IDLE_LOOKUP_COMMAND = [
    "/usr/sbin/ioreg",
    "-c",
    "IOHIDSystem",
    "-r",
    "-d",
    "1",
    "-k",
    "HIDIdleTime",
]
IDLE_NANOSECONDS = re.compile(r'"HIDIdleTime" = (\d+)')
COMPUTER_USE_ACTION = re.compile(r".*desktop[-_]computer[-_]use[-_]+(act|script)")
SCREEN_TAKING_WINDOW_OPERATIONS = frozenset({"raise", "full_screen"})
SCREEN_TAKING_SCRIPT = re.compile(
    r"\bactivate\b|\bset\b.*\bfrontmost\b.*\bto true\b|\bfrontmost\s*=\s*true\b"
    r"|\bkeystroke\b|\bkey code\b|\bkeyCode\b",
    re.IGNORECASE,
)
BACKGROUND_OPEN_OPTION = re.compile(r"-[A-Za-z]*g[A-Za-z]*|--background")
ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=.*", re.DOTALL)
ASKED_TO_SEE = "LUCAS_ASKED_TO_SEE=1"
WAIT_COMMAND = "~/.claude/skills/dotfiles/library/skills/desktop/scripts/wait-until-away.sh"
DENIAL_REASON = (
    "Lucas is using this Mac right now and this would take the screen or the keyboard "
    "from him. Do it behind his window: `open -g`, or the desktop-computer-use tools "
    "without `front`, `raise`, `activate` or `keystroke`. When it works only in front, "
    f"run `{WAIT_COMMAND}` in the background and do it when that ends. It is still "
    "your work: do not hand it to him. If he asked to see this now, "
    f"put `{ASKED_TO_SEE}` before the shell command."
)


def _steps_take_the_screen(steps) -> bool:
    return any(
        step.get("front") is True
        or step.get("op") in SCREEN_TAKING_WINDOW_OPERATIONS
        or (
            step.get("do") == "drag"
            and isinstance(step.get("to"), dict)
            and "window" in step["to"]
        )
        for step in steps
        if isinstance(step, dict)
    )


def _opens_in_front(words: list[str]) -> bool:
    options = words[1 : words.index("--args")] if "--args" in words else words[1:]
    return bool(options) and not any(
        BACKGROUND_OPEN_OPTION.fullmatch(option) for option in options
    )


def _command_takes_the_screen(command: str) -> bool:
    if "open" not in command and "osascript" not in command:
        return False
    from shell_data_heredoc_bodies import shell_text_outside_data_heredoc_bodies
    from shell_simple_commands import simple_commands_in

    for prefixed_words in simple_commands_in(
        shell_text_outside_data_heredoc_bodies(command)
    ):
        words = list(dropwhile(ASSIGNMENT.fullmatch, prefixed_words))
        if not words or ASKED_TO_SEE in prefixed_words:
            continue
        program = words[0].rsplit("/", 1)[-1]
        if program == "open" and _opens_in_front(words):
            return True
        if program == "osascript" and SCREEN_TAKING_SCRIPT.search(command):
            return True
    return False


def takes_the_screen(tool_name: str, tool_input: dict) -> bool:
    if tool_name == "Bash":
        return _command_takes_the_screen(tool_input.get("command") or "")
    action = COMPUTER_USE_ACTION.fullmatch(tool_name)
    if action is None:
        return False
    if action[1] == "script":
        return bool(SCREEN_TAKING_SCRIPT.search(str(tool_input.get("code", ""))))
    steps = tool_input.get("steps")
    return isinstance(steps, list) and _steps_take_the_screen(steps)


def seconds_since_last_input() -> float | None:
    from direct_program import DirectProgram

    try:
        _, output, _ = DirectProgram(IDLE_LOOKUP_COMMAND).finish(
            IDLE_LOOKUP_TIMEOUT_SECONDS
        )
    except (OSError, TimeoutError):
        return None
    idle = IDLE_NANOSECONDS.search(output)
    return int(idle[1]) / 1e9 if idle else None


def handle(hook_input):
    if sys.platform != "darwin" or not takes_the_screen(
        hook_input.get("tool_name", ""), hook_input.get("tool_input") or {}
    ):
        return None
    idle_seconds = seconds_since_last_input()
    if idle_seconds is None or idle_seconds >= SECONDS_AWAY_BEFORE_THE_SCREEN_IS_FREE:
        return None
    return HandlerResult(decision="deny", reason=DENIAL_REASON)

from __future__ import annotations

import json
import os
import re
import time
from collections import namedtuple

from hook_state_directory import hook_state_directory

FOREGROUND_LIFETIME_SECONDS = 15 * 60
BACKGROUND_LIFETIME_SECONDS = 60 * 60
CLOCK_GRANULARITY_SECONDS = 0.02

NAMES_THE_PATH = 3
NAMES_ITS_FOLDER = 2
POINTS_AT_THE_TREE = 1
POINTS_ELSEWHERE = 0

ShellWindow = namedtuple(
    "ShellWindow",
    "path session_id opened_at in_background task_id command working_trees"
    " dirty_before working_directory",
    defaults=("", (), {}, ""),
)


def open_window(
    hook_input: dict, working_trees: list[str], dirty_before: dict[str, list[str]]
) -> None:
    _write(
        ShellWindow(
            _window_path(hook_input),
            hook_input.get("session_id", ""),
            time.time() - CLOCK_GRANULARITY_SECONDS,
            False,
            "",
            str(hook_input["tool_input"].get("command", "")),
            working_trees,
            dirty_before,
            hook_input.get("cwd") or os.getcwd(),
        )
    )


def keep_window_in_background(window: ShellWindow, task_id: str) -> None:
    _write(window._replace(in_background=True, task_id=task_id))


def window_of(hook_input: dict) -> ShellWindow | None:
    return _read(_window_path(hook_input))


def background_task_id(hook_input: dict) -> str:
    response = hook_input.get("tool_response")
    if not isinstance(response, dict):
        return ""
    return str(response.get("backgroundTaskId") or "")


def outlived_its_foreground_wait(window: ShellWindow, hook_input: dict) -> bool:
    tool_input = hook_input["tool_input"]
    if tool_input.get("background") is True:
        return True
    foreground_wait = tool_input.get("timeout") or tool_input.get("yield_time_ms")
    if not isinstance(foreground_wait, int | float):
        return False
    return (time.time() - window.opened_at) * 1000 >= foreground_wait


def close_window(window: ShellWindow) -> None:
    try:
        os.remove(window.path)
    except FileNotFoundError:
        pass


def open_windows() -> list[ShellWindow]:
    windows = []
    for entry in os.scandir(_windows_directory()):
        window = None if "." in entry.name else _read(entry.path)
        if window is None:
            continue
        if _has_expired(window):
            close_window(window)
        else:
            windows.append(window)
    return windows


def rivals_for(
    window: ShellWindow, dirty, working_tree: str, windows: list[ShellWindow]
) -> list[ShellWindow]:
    own_claim = claim_of(window, dirty.path, working_tree)
    return [
        other
        for other in windows
        if other.session_id != window.session_id
        and other.opened_at <= dirty.changed_at
        and claim_of(other, dirty.path, working_tree)
        >= max(own_claim, POINTS_AT_THE_TREE)
    ]


def may_settle(
    window: ShellWindow, dirty, working_tree: str, windows: list[ShellWindow]
) -> bool:
    if window.opened_at > dirty.changed_at:
        return False
    own_claim = claim_of(window, dirty.path, working_tree)
    for other in windows:
        if other.path == window.path or other.opened_at > dirty.changed_at:
            continue
        other_claim = claim_of(other, dirty.path, working_tree)
        if other.in_background and other_claim < NAMES_ITS_FOLDER:
            continue
        if other_claim > own_claim:
            return False
        if other_claim == own_claim and not other.in_background:
            return False
    return True


def claim_of(window: ShellWindow, path: str, working_tree: str) -> int:
    if working_tree not in window.working_trees:
        return POINTS_ELSEWHERE
    if _names(os.path.basename(path), window.command):
        return NAMES_THE_PATH
    folder = os.path.dirname(path)
    places = f"{window.working_directory}\n{window.command}"
    if folder != working_tree and _names(os.path.basename(folder), places):
        return NAMES_ITS_FOLDER
    return POINTS_AT_THE_TREE


def _names(name: str, text: str) -> bool:
    return bool(re.search(rf"(?<![\w.-]){re.escape(name)}(?![\w-]|\.\w)", text))


def _has_expired(window: ShellWindow) -> bool:
    lifetime = (
        BACKGROUND_LIFETIME_SECONDS
        if window.in_background
        else FOREGROUND_LIFETIME_SECONDS
    )
    return time.time() - window.opened_at > lifetime


def _windows_directory() -> str:
    directory = os.path.join(hook_state_directory(), "shell-command-windows")
    os.makedirs(directory, mode=0o700, exist_ok=True)
    return directory


def _window_path(hook_input: dict) -> str:
    tool_input = hook_input.get("tool_input")
    command = tool_input.get("command", "") if isinstance(tool_input, dict) else ""
    call_identity = hook_input.get("tool_use_id") or _digest(str(command))
    identity = f"{hook_input.get('session_id', '')}-{call_identity}"
    name = re.sub(r"[^A-Za-z0-9_-]", "_", identity)
    return os.path.join(_windows_directory(), name)


def _digest(command: str) -> str:
    import hashlib

    return hashlib.sha256(command.encode("utf-8", "surrogateescape")).hexdigest()[:24]


def _write(window: ShellWindow) -> None:
    temporary_path = f"{window.path}.{os.getpid()}"
    with open(temporary_path, "w") as window_file:
        json.dump(window[1:], window_file)
    os.replace(temporary_path, window.path)


def _read(path: str) -> ShellWindow | None:
    try:
        with open(path) as window_file:
            return ShellWindow(path, *json.load(window_file))
    except (OSError, TypeError, ValueError):
        return None

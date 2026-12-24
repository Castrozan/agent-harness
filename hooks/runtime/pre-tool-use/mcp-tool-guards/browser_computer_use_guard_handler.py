from __future__ import annotations

import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

_MODULE_DIRECTORY = Path(__file__).resolve().parent
for _shared_module_candidate_directory in [_MODULE_DIRECTORY] + [
    ancestor / "common" for ancestor in _MODULE_DIRECTORY.parents
]:
    _shared_module_candidate_path = str(_shared_module_candidate_directory)
    if (
        _shared_module_candidate_directory.is_dir()
        and _shared_module_candidate_path not in sys.path
    ):
        sys.path.insert(0, _shared_module_candidate_path)

from hook_dispatch import HandlerResult  # noqa: E402

COMPUTER_USE_TOOL_NAME_PREFIX = re.compile(r".*desktop[-_]computer[-_]use[-_]+")
CHROME_CONSENT_WINDOW_TITLE = "Allow remote debugging?"
SINGLE_LEFT_CLICK_IN_PLACE = ("click", "left", 1, "none")
STEP_SEQUENCE_ACTION = "run_steps"
WEB_ADDRESS = re.compile(r"\s*https?:", re.IGNORECASE)
WINDOW_DISCOVERY_ACTION = "list_windows"
APPLICATION_INPUT_KEYS = ("target_app", "bundle_id", "app")
WINDOW_INPUT_KEYS = ("target_window_id", "window_id")
WINDOW_LOOKUP_TIMEOUT_SECONDS = 2
BROWSER_APPLICATION_NAMES = frozenset(
    {
        "app.zen-browser.zen",
        "arc",
        "brave browser",
        "chromium",
        "com.apple.safari",
        "com.brave.browser",
        "com.google.chrome",
        "com.google.chrome.canary",
        "com.microsoft.edgemac",
        "company.thebrowser.browser",
        "firefox",
        "google chrome",
        "google chrome canary",
        "microsoft edge",
        "org.chromium.chromium",
        "org.mozilla.firefox",
        "safari",
        "zen",
    }
)
LIST_DESKTOP_WINDOWS_SCRIPT = (
    "ObjC.import('CoreGraphics');"
    "JSON.stringify(ObjC.deepUnwrap(ObjC.castRefToObject("
    "$.CGWindowListCopyWindowInfo(0, 0))).map(function (window) {"
    "return [window.kCGWindowNumber, window.kCGWindowOwnerName,"
    " window.kCGWindowName || ''];}))"
)
DENIAL_REASON = (
    "Computer use never drives a browser. Load the browser skill and use the "
    "chrome-devtools CLI: its click, fill and press_key commands dispatch real "
    "input events, and take_snapshot and take_screenshot observe the page. "
    "If chrome-devtools cannot do this, report that instead of working around it."
)


@dataclass(frozen=True)
class DesktopWindow:
    identifier: int
    owner_name: str
    title: str


def open_desktop_windows() -> list[DesktopWindow]:
    try:
        completed_lookup = subprocess.run(
            [
                "/usr/bin/osascript",
                "-l",
                "JavaScript",
                "-e",
                LIST_DESKTOP_WINDOWS_SCRIPT,
            ],
            capture_output=True,
            text=True,
            timeout=WINDOW_LOOKUP_TIMEOUT_SECONDS,
            check=False,
        )
        window_rows = json.loads(completed_lookup.stdout)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return []
    return [DesktopWindow(*window_row) for window_row in window_rows]


def is_browser_name(application_name) -> bool:
    return (
        isinstance(application_name, str)
        and application_name.strip().lower() in BROWSER_APPLICATION_NAMES
    )


def requested_window_identifier(tool_input):
    for window_input_key in WINDOW_INPUT_KEYS:
        window_identifier = tool_input.get(window_input_key)
        if isinstance(window_identifier, int):
            return window_identifier
    return None


def names_browser_application(tool_input) -> bool:
    return any(
        is_browser_name(tool_input.get(application_input_key))
        for application_input_key in APPLICATION_INPUT_KEYS
    )


def opens_web_address(tool_input) -> bool:
    return bool(WEB_ADDRESS.match(str(tool_input.get("path", ""))))


def targets_browser(tool_input, window_identifier, desktop_windows) -> bool:
    for desktop_window in desktop_windows:
        if desktop_window.identifier == window_identifier:
            return is_browser_name(desktop_window.owner_name)
    return names_browser_application(tool_input)


def is_single_left_click_in_place(action, tool_input) -> bool:
    return (
        action,
        tool_input.get("button", "left"),
        tool_input.get("count", 1),
        tool_input.get("focus_strategy"),
    ) == SINGLE_LEFT_CLICK_IN_PLACE


def is_chrome_consent_click(action, tool_input, desktop_windows) -> bool:
    return is_single_left_click_in_place(action, tool_input) and any(
        is_browser_name(desktop_window.owner_name)
        and desktop_window.title == CHROME_CONSENT_WINDOW_TITLE
        for desktop_window in desktop_windows
    )


def step_calls(tool_input):
    steps = tool_input.get("steps")
    if not isinstance(steps, list):
        return []
    return [
        (step.get("tool"), step.get("args") or {})
        for step in steps
        if isinstance(step, dict) and isinstance(step.get("args") or {}, dict)
    ]


def any_step_drives_browser(action, tool_input) -> bool:
    return action == STEP_SEQUENCE_ACTION and any(
        drives_browser(step_action, step_input)
        for step_action, step_input in step_calls(tool_input)
    )


def acts_on_browser_window(action, tool_input) -> bool:
    window_identifier = requested_window_identifier(tool_input)
    if window_identifier is None and not names_browser_application(tool_input):
        return False
    desktop_windows = open_desktop_windows()
    return targets_browser(
        tool_input, window_identifier, desktop_windows
    ) and not is_chrome_consent_click(action, tool_input, desktop_windows)


def drives_browser(action, tool_input) -> bool:
    return (
        any_step_drives_browser(action, tool_input)
        or opens_web_address(tool_input)
        or acts_on_browser_window(action, tool_input)
    )


def handle(hook_input):
    action = COMPUTER_USE_TOOL_NAME_PREFIX.sub("", hook_input.get("tool_name", ""))
    tool_input = hook_input.get("tool_input", {}) or {}
    if action == WINDOW_DISCOVERY_ACTION or not drives_browser(action, tool_input):
        return None
    return HandlerResult(decision="deny", reason=DENIAL_REASON)

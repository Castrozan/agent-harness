import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from hook_dispatch import HookHandler, handler_matches_tool
from hook_module_loader import import_hyphenated_hook_module

guard = import_hyphenated_hook_module("browser_computer_use_guard_handler")
pre_tool_use_dispatcher = import_hyphenated_hook_module("pre-tool-use-dispatcher")

CLAUDE_PREFIX = "mcp__plugin_dotfiles_desktop-computer-use__"
CHROME_PAGE = guard.DesktopWindow(100, "Google Chrome")
TERMINAL = guard.DesktopWindow(200, "Ghostty")


@pytest.fixture
def desktop_windows(monkeypatch):
    def install(*windows):
        monkeypatch.setattr(guard, "open_desktop_windows", lambda: list(windows))

    install(CHROME_PAGE, TERMINAL)
    return install


def decide(action, tool_input):
    return guard.handle(
        {"tool_name": f"{CLAUDE_PREFIX}{action}", "tool_input": tool_input}
    )


def computer_use_handler():
    return next(
        handler
        for handler in pre_tool_use_dispatcher.PRE_TOOL_USE_HANDLERS
        if handler.handler_module_name == "browser_computer_use_guard_handler"
    )


@pytest.mark.parametrize(
    "action,tool_input",
    [
        ("act", {"window": "Google Chrome", "steps": [{"do": "click"}]}),
        ("act", {"window": "chrome", "steps": [{"do": "click"}]}),
        ("act", {"window": "w100", "steps": [{"do": "click"}]}),
        ("view", {"window": "Safari"}),
        ("look", {"window": "w100"}),
        ("open", {"app": "Firefox"}),
        ("open", {"app": "Notes", "files": ["https://example.com"]}),
        ("script", {"code": 'tell application "Google Chrome" to activate'}),
        ("script", {"code": 'open location "https://example.com"'}),
    ],
)
def test_denies_computer_use_that_targets_a_browser(
    desktop_windows, action, tool_input
):
    assert decide(action, tool_input).decision == "deny"


@pytest.mark.parametrize(
    "action,tool_input",
    [
        ("windows", {"find": "Chrome"}),
        ("act", {"window": "w200", "steps": [{"do": "click"}]}),
        ("act", {"window": "FortiClient", "steps": [{"do": "click"}]}),
        ("act", {"steps": [{"do": "press", "key": "cmd+s"}]}),
        ("view", {"window": "w999"}),
        ("look", {"window": "screen"}),
        ("open", {"app": "Preview", "files": ["/Users/someone/report.pdf"]}),
        ("script", {"code": 'tell application "Notes" to count notes'}),
    ],
)
def test_allows_computer_use_that_does_not_target_a_browser(
    desktop_windows, action, tool_input
):
    assert decide(action, tool_input) is None


def test_named_browser_is_still_denied_when_window_lookup_fails(monkeypatch):
    monkeypatch.setattr(guard, "open_desktop_windows", lambda: [])
    assert decide("act", {"window": "Google Chrome"}).decision == "deny"


def test_a_browser_named_with_its_bundle_suffix_is_denied(desktop_windows):
    assert decide("open", {"app": "Brave Browser.app"}).decision == "deny"


def test_dispatcher_routes_only_computer_use_tool_names_to_the_guard():
    handler = computer_use_handler()
    assert isinstance(handler, HookHandler)
    for tool_name in [
        "mcp__plugin_dotfiles_desktop-computer-use__click",
        "mcp__desktop-computer-use__click",
        "desktop-computer-use_click",
    ]:
        assert handler_matches_tool(handler, tool_name)
    for tool_name in ["Bash", "mcp__codex__codex", "Read"]:
        assert not handler_matches_tool(handler, tool_name)

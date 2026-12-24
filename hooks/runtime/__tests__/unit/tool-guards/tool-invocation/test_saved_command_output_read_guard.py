import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent))

from hook_module_loader import import_hyphenated_hook_module  # noqa: E402

pre_tool_use_dispatcher = import_hyphenated_hook_module("pre-tool-use-dispatcher")
hook_dispatch = sys.modules["hook_dispatch"]

LINE = "x" * 99 + "\n"
SAVED_OUTPUT_LOCATIONS = [
    ".claude/projects/project/session/tool-results/abc.txt",
    "claude-503/project/session/tasks/abc.output",
]


@pytest.fixture(autouse=True)
def declared_output_limit(monkeypatch):
    monkeypatch.setenv("BASH_MAX_OUTPUT_LENGTH", "16000")


def write_file(root, location, line_count):
    path = root / location
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(LINE * line_count)
    return path


def read_decision(path, **read_range):
    handlers = [
        handler
        for handler in pre_tool_use_dispatcher.PRE_TOOL_USE_HANDLERS
        if handler.handler_module_name == "saved_command_output_read_guard_handler"
    ]
    assert handlers
    return hook_dispatch.run_handlers(
        {
            "hook_event_name": "PreToolUse",
            "tool_name": "Read",
            "tool_input": {"file_path": str(path), **read_range},
        },
        handlers,
        "claude",
    ).decision


@pytest.mark.parametrize("location", SAVED_OUTPUT_LOCATIONS)
def test_only_reads_larger_than_the_command_output_limit_are_denied(tmp_path, location):
    path = write_file(tmp_path, location, 500)
    assert read_decision(path) == "deny"
    assert read_decision(path, offset=60) == "deny"
    assert read_decision(path, limit=161) == "deny"
    assert read_decision(path, limit=160) != "deny"
    assert read_decision(path, offset=341) != "deny"


def test_other_and_missing_files_are_never_denied(tmp_path):
    assert read_decision(write_file(tmp_path, "project/notes.txt", 500)) != "deny"
    assert read_decision(tmp_path / SAVED_OUTPUT_LOCATIONS[0]) != "deny"

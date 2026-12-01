import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from hook_module_loader import import_hyphenated_hook_module  # noqa: E402

question_tool_guard_handler = import_hyphenated_hook_module(
    "question_tool_guard_handler"
)
pre_tool_use_dispatcher = import_hyphenated_hook_module("pre-tool-use-dispatcher")
hook_dispatch = sys.modules["hook_dispatch"]

QUESTION_TOOL_NAME_BY_SURFACE = {
    "claude": "AskUserQuestion",
    "opencode": "question",
    "codex": "request_user_input",
    "hermes": "clarify",
}


def registered_question_tool_guard():
    return next(
        handler
        for handler in pre_tool_use_dispatcher.PRE_TOOL_USE_HANDLERS
        if handler.handler_module_name == "question_tool_guard_handler"
    )


@pytest.mark.parametrize("tool_name", sorted(QUESTION_TOOL_NAME_BY_SURFACE.values()))
def test_denies_every_question_tool_with_the_two_ways_forward(tool_name):
    result = question_tool_guard_handler.handle(
        {"tool_name": tool_name, "tool_input": {}}
    )
    assert result is not None
    assert result.decision == "deny"
    assert "decision model" in result.reason
    assert "end your turn" in result.reason
    assert result.system_message == result.reason


@pytest.mark.parametrize("tool_name", ["Bash", "Skill", "Agent", "Question", ""])
def test_leaves_other_tools_alone(tool_name):
    assert (
        question_tool_guard_handler.handle({"tool_name": tool_name, "tool_input": {}})
        is None
    )


def test_registration_matches_exactly_the_tools_the_handler_denies():
    assert (
        registered_question_tool_guard().tool_matcher
        == question_tool_guard_handler.QUESTION_TOOL_MATCHER
    )


@pytest.mark.parametrize("surface", sorted(QUESTION_TOOL_NAME_BY_SURFACE))
def test_dispatcher_chain_denies_the_question_tool_on_each_surface(surface):
    outcome = hook_dispatch.run_handlers(
        {
            "hook_event_name": "PreToolUse",
            "tool_name": QUESTION_TOOL_NAME_BY_SURFACE[surface],
            "tool_input": {"questions": []},
        },
        [registered_question_tool_guard()],
        surface,
    )
    assert outcome.decision == "deny"
    assert "decision model" in outcome.reason

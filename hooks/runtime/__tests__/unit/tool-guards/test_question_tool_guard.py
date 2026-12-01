import sys
from pathlib import Path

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


def test_question_tools_are_denied_across_surfaces_and_other_tools_are_allowed():
    handler = registered_question_tool_guard()
    assert handler.tool_matcher == question_tool_guard_handler.QUESTION_TOOL_MATCHER
    for surface, tool_name in QUESTION_TOOL_NAME_BY_SURFACE.items():
        result = question_tool_guard_handler.handle(
            {"tool_name": tool_name, "tool_input": {}}
        )
        assert result is not None
        assert result.decision == "deny"
        assert "orchestrator user list" in result.reason
        assert "orchestrator user add" in result.reason
        assert "end your turn" in result.reason
        assert result.system_message == result.reason
        outcome = hook_dispatch.run_handlers(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": tool_name,
                "tool_input": {"questions": []},
            },
            [handler],
            surface,
        )
        assert outcome.decision == "deny"
        assert "orchestrator user list" in outcome.reason
    for tool_name in ["Bash", "Skill", "Agent", "Question", ""]:
        assert (
            question_tool_guard_handler.handle(
                {"tool_name": tool_name, "tool_input": {}}
            )
            is None
        )

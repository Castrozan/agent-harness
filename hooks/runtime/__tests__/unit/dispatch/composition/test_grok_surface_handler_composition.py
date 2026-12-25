import sys
from pathlib import Path

import pytest

HOOKS_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(HOOKS_ROOT / "common"))

from codex_tool_payload import normalize_grok_tool_payload  # noqa: E402
from hook_dispatch import (  # noqa: E402
    GROK_SURFACE,
    HookHandler,
    handler_matches_tool,
    handler_runs_on_surface,
    requested_hook_surface,
)

DISPATCHERS_BY_REGISTRY_NAME = {
    "PRE_TOOL_USE_HANDLERS": "pre-tool-use-dispatcher",
    "POST_TOOL_USE_HANDLERS": "post-tool-use-dispatcher",
    "STOP_HANDLERS": "stop-dispatcher",
    "SESSION_START_HANDLERS": "session-start-dispatcher",
}

HANDLERS_REQUIRED_ON_THE_GROK_SURFACE = {
    "PRE_TOOL_USE_HANDLERS": {
        "prohibited_command_guard_handler",
        "destructive_command_guard_handler",
        "uncommitted_dotfiles_write_gate_handler",
        "mark_clean_dotfiles_before_edit_handler",
        "prohibited_words_guard_handler",
        "agent_instruction_file_authoring_router_handler",
        "documentation_authoring_router_handler",
        "directory_entry_guard_handler",
        "worktree_location_guard_handler",
        "merge_request_assignee_guard_handler",
        "blocked_skill_invocation_guard_handler",
        "url_to_skill_router_handler",
        "subagent_budget_guard_handler",
        "background_bash_anti_pattern_validator_handler",
    },
    "POST_TOOL_USE_HANDLERS": {
        "auto_format_handler",
        "record_changed_nix_file_handler",
        "record_dotfiles_write_handler",
        "commit_dotfiles_edit_handler",
        "code_shape_handler",
        "record_skill_invocation_handler",
        "line_count_limit_guard_handler",
    },
    "STOP_HANDLERS": {
        "wellput_hook_handler",
        "herdr_agent_session_report_handler",
    },
    "SESSION_START_HANDLERS": {
        "compaction_context_recovery_handler",
        "herdr_agent_session_report_handler",
        "rex_terminal_context_handler",
        "servant_identity_handler",
    },
}

HANDLERS_THAT_MUST_STAY_OFF_THE_GROK_SURFACE = {
    "PRE_TOOL_USE_HANDLERS": {
        "workspace_directory_injector_handler",
        "monitor_streaming_pattern_validator_handler",
    },
    "POST_TOOL_USE_HANDLERS": {
        "record_codex_skill_read_handler",
    },
    "SESSION_START_HANDLERS": {
        "session_context_handler",
        "codex_servant_status_handler",
    },
}


def handler_module_names_on_surface(registry_name, surface):
    from hook_module_loader import import_hyphenated_hook_module

    dispatcher = import_hyphenated_hook_module(
        DISPATCHERS_BY_REGISTRY_NAME[registry_name]
    )
    return {
        handler.handler_module_name
        for handler in getattr(dispatcher, registry_name)
        if handler_runs_on_surface(handler, surface)
    }


@pytest.mark.parametrize("registry_name", sorted(HANDLERS_REQUIRED_ON_THE_GROK_SURFACE))
def test_grok_surface_runs_expected_handlers(registry_name):
    running_on_grok = handler_module_names_on_surface(registry_name, GROK_SURFACE)
    assert HANDLERS_REQUIRED_ON_THE_GROK_SURFACE[registry_name] <= running_on_grok


@pytest.mark.parametrize(
    "registry_name", sorted(HANDLERS_THAT_MUST_STAY_OFF_THE_GROK_SURFACE)
)
def test_grok_surface_excludes_other_harness_specific_handlers(registry_name):
    running_on_grok = handler_module_names_on_surface(registry_name, GROK_SURFACE)
    assert HANDLERS_THAT_MUST_STAY_OFF_THE_GROK_SURFACE[registry_name].isdisjoint(
        running_on_grok
    )


@pytest.mark.parametrize(
    ("grok_tool_name", "claude_matcher"),
    [
        ("run_terminal_command", "Bash"),
        ("bash", "Bash"),
        ("search_replace", "Edit|Write"),
        ("write", "Edit|Write"),
        ("web_fetch", "WebFetch"),
        ("spawn_subagent", "Agent"),
    ],
)
def test_grok_tool_names_match_canonical_claude_matchers(
    grok_tool_name, claude_matcher
):
    handler = HookHandler(handle=lambda _: None, tool_matcher=claude_matcher)
    assert handler_matches_tool(handler, grok_tool_name)


def test_grok_file_tool_payload_normalizes_path_and_contents():
    edit_payload = normalize_grok_tool_payload(
        {"tool_name": "search_replace", "tool_input": {"path": "/project/demo.nix"}}
    )
    assert edit_payload["tool_input"]["file_path"] == "/project/demo.nix"

    write_payload = normalize_grok_tool_payload(
        {
            "tool_name": "write",
            "tool_input": {"path": "/project/demo.py", "contents": "x = 1\n"},
        }
    )
    assert write_payload["tool_input"]["file_path"] == "/project/demo.py"
    assert write_payload["tool_input"]["content"] == "x = 1\n"


def test_requested_hook_surface_parses_grok(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["pre-tool-use-dispatcher.py", "--surface=grok"])
    assert requested_hook_surface() == GROK_SURFACE

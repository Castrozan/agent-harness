import importlib.util
from pathlib import Path

import pytest

HOOKS_ROOT = Path(__file__).resolve().parents[3]
CODEX_TOOL_PAYLOAD_SOURCE = HOOKS_ROOT / "common" / "codex_tool_payload.py"

_spec = importlib.util.spec_from_file_location(
    "codex_tool_payload", CODEX_TOOL_PAYLOAD_SOURCE
)
codex_tool_payload = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(codex_tool_payload)

normalize_codex_tool_payload = codex_tool_payload.normalize_codex_tool_payload


def test_codex_shell_command_list_becomes_bash_string():
    normalized = normalize_codex_tool_payload(
        {"tool_name": "shell", "tool_input": {"command": ["git", "add", "-A"]}}
    )
    assert normalized["tool_name"] == "Bash"
    assert normalized["tool_input"]["command"] == "git add -A"


def test_codex_shell_quotes_arguments_with_spaces():
    normalized = normalize_codex_tool_payload(
        {
            "tool_name": "shell",
            "tool_input": {"command": ["git", "commit", "-m", "a b"]},
        }
    )
    assert normalized["tool_input"]["command"] == "git commit -m 'a b'"


@pytest.mark.parametrize(
    "flag,script", [("-lc", "git add -A"), ("-c", "echo hi\ngit add -A")]
)
def test_shell_interpreter_wrapper_exposes_the_script_it_would_run(flag, script):
    normalized = normalize_codex_tool_payload(
        {"tool_name": "shell", "tool_input": {"command": ["bash", flag, script]}}
    )
    assert normalized["tool_input"]["command"] == script


def test_shell_interpreter_without_a_command_flag_still_joins():
    normalized = normalize_codex_tool_payload(
        {"tool_name": "shell", "tool_input": {"command": ["bash", "script.sh"]}}
    )
    assert normalized["tool_input"]["command"] == "bash script.sh"


def test_apply_patch_shell_call_is_named_as_the_write_tool():
    payload = {
        "tool_name": "shell",
        "tool_input": {"command": ["apply_patch", "*** Begin Patch\n*** End Patch"]},
    }
    normalized = normalize_codex_tool_payload(payload)
    assert normalized["tool_name"] == "apply_patch"
    assert normalized["tool_input"] == payload["tool_input"]


@pytest.mark.parametrize(
    "payload",
    [
        {"tool_name": "Bash", "tool_input": {"command": "git add -A"}},
        {"tool_name": "apply_patch", "tool_input": {"input": "x"}},
    ],
)
def test_non_codex_shell_payload_is_left_untouched(payload):
    assert normalize_codex_tool_payload(payload) == payload

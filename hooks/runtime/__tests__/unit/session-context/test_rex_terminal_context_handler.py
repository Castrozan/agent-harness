import json
import subprocess

from hook_module_loader import import_hyphenated_hook_module

rex_terminal_context_handler = import_hyphenated_hook_module(
    "rex_terminal_context_handler"
)


def test_rex_learns_the_harness_session_from_the_hook_input(monkeypatch):
    hook_input = {"session_id": "19c8f6b7", "hook_event_name": "SessionStart"}
    received_inputs = []

    def run_rex(command, **options):
        received_inputs.append(options.get("input"))
        return subprocess.CompletedProcess(command, 0, "You're running in Rex.\n", "")

    monkeypatch.setenv("REX_BLOCK", "block:01")
    monkeypatch.setattr(
        rex_terminal_context_handler.shutil, "which", lambda _: "/bin/rex"
    )
    monkeypatch.setattr(rex_terminal_context_handler.subprocess, "run", run_rex)

    result = rex_terminal_context_handler.handle(hook_input)

    assert [json.loads(received) for received in received_inputs] == [hook_input]
    assert result.additional_context == "You're running in Rex."

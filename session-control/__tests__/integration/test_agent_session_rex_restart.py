import os
import subprocess
import sys

from agent_session_command_runner import (
    CONTINUATION_PROMPT,
    REX_PANE_COMMAND,
    SESSION_IDENTIFIER,
    deferred_pane_manager_calls,
    run_command,
)
from agent_session_rex_fixture import (
    REX_BLOCK_IDENTIFIER,
    REX_REPLACEMENT_BLOCK_IDENTIFIER,
    REX_WORKING_DIRECTORY,
    rex_environment,
    rex_program_status_event,
)

REX_RESTART_CALL_COUNT = 8


def test_rex_restart_replaces_the_pane_and_prompts_the_resumed_agent(tmp_path):
    result = run_command(
        tmp_path,
        ["restart"],
        rex_environment(
            events=[rex_program_status_event(REX_REPLACEMENT_BLOCK_IDENTIFIER, "idle")]
        ),
    )

    assert result.returncode == 0
    calls = deferred_pane_manager_calls(tmp_path, REX_RESTART_CALL_COUNT)
    assert len(calls) == REX_RESTART_CALL_COUNT
    replacement_call = next(call for call in calls if call.startswith("split "))
    assert replacement_call.startswith(
        f"split -b {REX_BLOCK_IDENTIFIER} --focus=false --json "
        f"--cwd {REX_WORKING_DIRECTORY} -- "
    )
    assert replacement_call.endswith(
        f"run-after-exit {os.getpid()} -- claude --resume {SESSION_IDENTIFIER}"
    )
    assert calls.index(replacement_call) < calls.index(
        f"block close {REX_BLOCK_IDENTIFIER}"
    )
    prompt_call = f"send -b {REX_REPLACEMENT_BLOCK_IDENTIFIER} {CONTINUATION_PROMPT}"
    assert calls.index(prompt_call) < calls.index(
        f"send-key -b {REX_REPLACEMENT_BLOCK_IDENTIFIER} enter"
    )


def test_the_replacement_resumes_only_after_the_previous_agent_exits():
    previous_agent = subprocess.Popen(["sleep", "0.4"])
    previous_agent_probe = (
        f"kill -0 {previous_agent.pid} 2>/dev/null && echo running || echo exited"
    )
    replacement = subprocess.Popen(
        [
            sys.executable,
            str(REX_PANE_COMMAND),
            "run-after-exit",
            str(previous_agent.pid),
            "--",
            "sh",
            "-c",
            previous_agent_probe,
        ],
        stdout=subprocess.PIPE,
        text=True,
    )
    previous_agent.wait()
    replacement_output, _ = replacement.communicate(timeout=10)

    assert replacement_output.strip() == "exited"

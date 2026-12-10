import os
import subprocess
import sys

import pytest
from agent_session_command_runner import (
    CONTINUATION_PROMPT,
    REX_PANE_COMMAND,
    SESSION_IDENTIFIER,
    deferred_pane_manager_calls,
    run_command,
)
from agent_session_rex_fixture import (
    REX_BLOCK_IDENTIFIER,
    REX_OTHER_WINDOW_IDENTIFIER,
    REX_REPLACEMENT_BLOCK_IDENTIFIER,
    REX_WORKING_DIRECTORY,
    rex_environment,
    rex_program_status_event,
    rex_session_view,
)

REX_RESTART_CALL_COUNT = 9
REX_PRESENTATION_CALL_PREFIXES = ("block focus ", "zoom ")
FOCUS_REPLACEMENT_CALL = (
    f"block focus -s {REX_REPLACEMENT_BLOCK_IDENTIFIER} "
    f"{REX_REPLACEMENT_BLOCK_IDENTIFIER}"
)
ZOOM_REPLACEMENT_CALL = (
    f"zoom -s {REX_REPLACEMENT_BLOCK_IDENTIFIER} "
    f"-b {REX_REPLACEMENT_BLOCK_IDENTIFIER} --on"
)


@pytest.mark.parametrize(
    ("session_view", "presentation_calls"),
    [
        pytest.param(rex_session_view(), [], id="unfocused pane"),
        pytest.param(
            rex_session_view(REX_BLOCK_IDENTIFIER),
            [FOCUS_REPLACEMENT_CALL],
            id="focused pane",
        ),
        pytest.param(
            rex_session_view(REX_BLOCK_IDENTIFIER, REX_BLOCK_IDENTIFIER),
            [ZOOM_REPLACEMENT_CALL],
            id="zoomed pane",
        ),
        pytest.param(
            rex_session_view(
                REX_BLOCK_IDENTIFIER,
                REX_BLOCK_IDENTIFIER,
                REX_OTHER_WINDOW_IDENTIFIER,
            ),
            [],
            id="zoomed pane in a background window",
        ),
    ],
)
def test_rex_restart_replaces_the_pane_and_prompts_the_resumed_agent(
    tmp_path, session_view, presentation_calls
):
    result = run_command(
        tmp_path,
        ["restart"],
        rex_environment(
            events=[rex_program_status_event(REX_REPLACEMENT_BLOCK_IDENTIFIER, "idle")],
            session_view=session_view,
        ),
    )

    assert result.returncode == 0
    expected_call_count = REX_RESTART_CALL_COUNT + len(presentation_calls)
    calls = deferred_pane_manager_calls(tmp_path, expected_call_count)
    assert len(calls) == expected_call_count
    assert [
        call for call in calls if call.startswith(REX_PRESENTATION_CALL_PREFIXES)
    ] == presentation_calls
    for presentation_call in presentation_calls:
        assert calls.index(presentation_call) < calls.index(
            f"block close {REX_BLOCK_IDENTIFIER}"
        )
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

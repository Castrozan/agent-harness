import time

import pytest

from agent_session_command_runner import (
    TURN_END_WAIT_CALL,
    deferred_pane_manager_calls,
    pane_manager_calls,
    run_command,
)
from agent_session_rex_fixture import (
    REX_BLOCK_IDENTIFIER,
    rex_environment,
    rex_program_status_event,
)

HERDR_SUBMISSION_CALLS = [TURN_END_WAIT_CALL, "agent prompt w1:p2 /compact"]
REX_SUBMISSION_CALLS = [
    f"send -b {REX_BLOCK_IDENTIFIER} /compact",
    f"send-key -b {REX_BLOCK_IDENTIFIER} enter",
]
REX_CALL_COUNT_BEFORE_SUBMISSION = 4
SUBMISSION_CALL_PREFIXES = ("agent prompt", "send")
REX_EVENTS_WITHOUT_A_TURN_END = [
    rex_program_status_event("block:neighbour", "done"),
    rex_program_status_event(REX_BLOCK_IDENTIFIER, "done", "background-task"),
    rex_program_status_event(REX_BLOCK_IDENTIFIER, "blocked"),
]


@pytest.mark.parametrize(
    ("environment", "expected_call_count", "submission_calls"),
    [
        pytest.param({}, 2, HERDR_SUBMISSION_CALLS, id="herdr"),
        pytest.param(
            {"CLAWDE_AGENT_NAME": "steward"},
            2,
            HERDR_SUBMISSION_CALLS,
            id="herdr-clawde-owned",
        ),
        pytest.param(
            rex_environment(),
            REX_CALL_COUNT_BEFORE_SUBMISSION + 2,
            REX_SUBMISSION_CALLS,
            id="rex",
        ),
        pytest.param(
            {**rex_environment(), "CLAWDE_AGENT_NAME": "steward"},
            REX_CALL_COUNT_BEFORE_SUBMISSION + 2,
            REX_SUBMISSION_CALLS,
            id="rex-clawde-owned",
        ),
    ],
)
def test_compact_submits_the_command_only_after_the_turn_ends(
    tmp_path, environment, expected_call_count, submission_calls
):
    result = run_command(tmp_path, ["compact"], environment)

    assert result.returncode == 0
    assert "queued" in result.stdout
    calls = deferred_pane_manager_calls(tmp_path, expected_call_count)
    assert len(calls) == expected_call_count
    assert calls[-len(submission_calls) :] == submission_calls


@pytest.mark.parametrize(
    ("environment", "expected_call_count"),
    [
        pytest.param({"HERDR_WAIT_EXIT_STATUS": "1"}, 1, id="herdr-wait-fails"),
        pytest.param(
            rex_environment(events=REX_EVENTS_WITHOUT_A_TURN_END),
            REX_CALL_COUNT_BEFORE_SUBMISSION,
            id="rex-stream-ends",
        ),
    ],
)
def test_compact_submits_nothing_when_the_turn_end_never_comes(
    tmp_path, environment, expected_call_count
):
    result = run_command(tmp_path, ["compact"], environment)

    assert result.returncode == 0
    assert len(deferred_pane_manager_calls(tmp_path, expected_call_count)) == (
        expected_call_count
    )
    time.sleep(0.5)
    settled_calls = pane_manager_calls(tmp_path)
    assert len(settled_calls) == expected_call_count
    assert not any(call.startswith(SUBMISSION_CALL_PREFIXES) for call in settled_calls)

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

CONTINUATION_PROMPT = "Compaction ended. Continue from where you left off."
HERDR_COMPACTION_CALLS = [
    TURN_END_WAIT_CALL,
    "agent prompt w1:p2 /compact --wait --until idle --until done --timeout 3600000",
]
HERDR_CONTINUATION_CALL = f"agent prompt w1:p2 {CONTINUATION_PROMPT}"
REX_SUBMISSION_CALLS = [
    f"send -b {REX_BLOCK_IDENTIFIER} /compact",
    f"send-key -b {REX_BLOCK_IDENTIFIER} enter",
    f"send -b {REX_BLOCK_IDENTIFIER} {CONTINUATION_PROMPT}",
    f"send-key -b {REX_BLOCK_IDENTIFIER} enter",
]
REX_CALL_COUNT_BEFORE_SUBMISSION = 4
REX_CALL_COUNT_AFTER_CONTINUATION = 11
SUBMISSION_CALL_PREFIXES = ("agent prompt", "send")
REX_EVENTS_WITHOUT_A_TURN_END = [
    rex_program_status_event("block:neighbour", "done"),
    rex_program_status_event(REX_BLOCK_IDENTIFIER, "done", "background-task"),
    rex_program_status_event(REX_BLOCK_IDENTIFIER, "blocked"),
]


@pytest.mark.parametrize(
    ("environment", "expected_calls"),
    [
        pytest.param(
            {}, [*HERDR_COMPACTION_CALLS, HERDR_CONTINUATION_CALL], id="continues"
        ),
        pytest.param(
            {"HERDR_PROMPT_WAIT_EXIT_STATUS": "1"},
            [*HERDR_COMPACTION_CALLS, TURN_END_WAIT_CALL, HERDR_CONTINUATION_CALL],
            id="continues-when-compaction-never-starts",
        ),
        pytest.param(
            {"CLAWDE_AGENT_NAME": "steward"},
            [*HERDR_COMPACTION_CALLS, HERDR_CONTINUATION_CALL],
            id="clawde-owned",
        ),
    ],
)
def test_herdr_compacts_after_the_turn_then_continues(
    tmp_path, environment, expected_calls
):
    result = run_command(tmp_path, ["compact"], environment)

    assert result.returncode == 0
    assert "queued" in result.stdout
    assert deferred_pane_manager_calls(tmp_path, len(expected_calls)) == expected_calls


@pytest.mark.parametrize(
    "environment",
    [
        pytest.param(rex_environment(), id="continues"),
        pytest.param(
            rex_environment(
                events=[rex_program_status_event(REX_BLOCK_IDENTIFIER, "error")]
            ),
            id="continues-when-the-turn-errors",
        ),
        pytest.param(
            {**rex_environment(), "CLAWDE_AGENT_NAME": "steward"}, id="clawde-owned"
        ),
    ],
)
def test_rex_compacts_after_the_turn_then_continues(tmp_path, environment):
    result = run_command(tmp_path, ["compact"], environment)

    assert result.returncode == 0
    assert "queued" in result.stdout
    calls = deferred_pane_manager_calls(tmp_path, REX_CALL_COUNT_AFTER_CONTINUATION)
    assert len(calls) == REX_CALL_COUNT_AFTER_CONTINUATION
    assert [
        call for call in calls if call.startswith(SUBMISSION_CALL_PREFIXES)
    ] == REX_SUBMISSION_CALLS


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

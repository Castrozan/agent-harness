import sys
from importlib import import_module
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[3] / "definitions/supervised-session/scripts"),
)
transcript_rows = import_module("transcript_rows")
activity_module = import_module("supervised_session.observation.activity")
liveness_module = import_module("supervised_session.observation.liveness")
redaction_module = import_module("supervised_session.observation.redaction")
rendering_module = import_module("supervised_session.observation.rendering")

START = transcript_rows.START
stamp = transcript_rows.stamp
row = transcript_rows.row
event = transcript_rows.event
tool_call = transcript_rows.tool_call
twice_run_worker_rows = transcript_rows.twice_run_worker_rows
SECRET_VALUES = st.text(
    alphabet="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
    min_size=12,
    max_size=40,
)


def test_activity_describes_only_the_latest_invocation_of_a_repeated_step():
    [activity] = activity_module.step_activities(twice_run_worker_rows())
    assert activity.step == "work_1"
    assert activity.state == activity_module.RUNNING
    assert activity.tool_calls == 2
    assert activity.open_tool_calls == ("Bash command=pytest -q",)
    assert activity.last_action == "Bash command=pytest -q"
    assert activity.started_at == START + 10
    assert activity.last_event_at == START + 50
    assert activity.longest_gap == 37
    assert activity.cost == 0.25


def test_a_command_reported_as_a_subtask_counts_as_a_tool_call():
    command = {"taskId": "c1", "description": "bash -lc ls"}
    rows = [
        row(0, "node_start", "plan"),
        event(1, "plan", "subtask", status="started", taskId="c0", description="cat"),
        event(2, "plan", "subtask", status="completed", taskId="c0", description="cat"),
        event(3, "plan", "subtask", status="started", **command),
    ]
    [activity] = activity_module.step_activities(rows)
    assert activity.tool_calls == 2
    assert activity.open_tool_calls == ("subtask started: bash -lc ls",)


def test_spend_counts_failed_attempts_and_ignores_the_run_total_row():
    rows = [
        row(1, "node_error", "plan", cost_usd=1.5, error="dropped"),
        row(2, "node_complete", "plan", cost_usd=0.5),
        {"ts": stamp(3), "type": "workflow_complete", "cost_usd": 2.0},
    ]
    assert activity_module.total_cost(rows) == 2.0
    assert activity_module.total_cost([row(1, "node_start", "plan")]) is None


@pytest.mark.parametrize(
    ("silence", "owner_alive", "verdict"),
    [
        (119, True, "ACTIVE"),
        (120, True, "QUIET"),
        (599, None, "QUIET"),
        (600, True, "SILENT"),
        (5, False, "STALLED"),
    ],
)
def test_liveness_verdict_turns_at_two_and_ten_minutes(silence, owner_alive, verdict):
    assert liveness_module.liveness(silence, 30, owner_alive).startswith(verdict)


def test_a_step_cut_off_by_a_finished_run_is_not_reported_as_live():
    [activity] = activity_module.step_activities(twice_run_worker_rows())
    line = liveness_module.activity_line(activity, START + 9000, False, None)
    assert line.endswith("interrupted when the run ended")


@given(SECRET_VALUES, st.sampled_from(["Bearer {}", "token={}", 'api_key: "{}"']))
def test_no_secret_value_survives_redaction(secret, carrier):
    rendered = redaction_module.one_line(f"curl -H x {carrier.format(secret)} done")
    assert secret not in rendered
    assert redaction_module.REDACTED in rendered


@pytest.mark.parametrize(
    ("rendered_row", "expected"),
    [
        (tool_call(0, "plan", "a", name="Grep", pattern="x"), "Grep pattern=x"),
        (
            event(
                0, "plan", "tool_call_update", status="failed", exitCode=2, output="no"
            ),
            "→ failed exit 2: no",
        ),
        (event(0, "plan", "agent_message_chunk", text="hi\nyou"), "says: hi you"),
        (event(0, "plan", "agent_thought_chunk", text="hm"), "thinks: hm"),
        (event(0, "plan", "warning", code="w1", message="slow"), "warning w1: slow"),
        (row(0, "exec_output", "check", exit_code=1, stdout_tail="bad"), "exit 1: bad"),
        (row(0, "node_error", "plan", error="lost"), "failed: lost"),
        (event(0, "plan", "heartbeat"), ""),
        (event(0, "plan", "hook"), ""),
        (row(0, "watchdog_reset", "plan"), ""),
    ],
)
def test_each_row_renders_as_one_line_and_noise_as_nothing(rendered_row, expected):
    assert rendering_module.render_row(rendered_row) == expected

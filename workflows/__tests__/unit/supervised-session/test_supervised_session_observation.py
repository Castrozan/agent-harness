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


SUBTASK_ROWS = [
    row(0, "node_start", "plan"),
    event(1, "plan", "subtask", status="started", taskId="c0", description="cat"),
    event(2, "plan", "subtask", status="completed", taskId="c0", description="cat"),
    event(
        3, "plan", "subtask", status="started", taskId="c1", description="bash -lc ls"
    ),
]


@pytest.mark.parametrize(
    ("rows", "expected"),
    [
        (
            twice_run_worker_rows(),
            {
                "step": "work_1",
                "state": activity_module.RUNNING,
                "tool_calls": 2,
                "open_tool_calls": ("Bash command=pytest -q",),
                "last_action": "Bash command=pytest -q",
                "started_at": START + 10,
                "last_event_at": START + 50,
                "longest_gap": 37,
                "cost": 0.25,
            },
        ),
        (
            SUBTASK_ROWS,
            {
                "tool_calls": 2,
                "open_tool_calls": ("subtask started: bash -lc ls",),
            },
        ),
    ],
    ids=["latest invocation of a repeated step", "command reported as a subtask"],
)
def test_activity_describes_the_latest_invocation_and_counts_reported_commands(
    rows, expected
):
    [activity] = activity_module.step_activities(rows)
    assert {name: getattr(activity, name) for name in expected} == expected


def test_spend_counts_failed_attempts_and_ignores_the_run_total_row():
    rows = [
        row(1, "node_error", "plan", cost_usd=1.5, error="dropped"),
        row(2, "node_complete", "plan", cost_usd=0.5),
        {"ts": stamp(3), "type": "workflow_complete", "cost_usd": 2.0},
    ]
    assert activity_module.total_cost(rows) == 2.0
    assert activity_module.total_cost([row(1, "node_start", "plan")]) is None


VERDICT_MARKERS = ("QUIET", "SILENT", "STALLED", "interrupted")


@pytest.mark.parametrize(
    ("silence", "run_is_live", "owner_alive", "markers"),
    [
        (119, True, True, []),
        (120, True, True, ["QUIET"]),
        (599, True, None, ["QUIET"]),
        (600, True, True, ["SILENT"]),
        (5, True, False, ["STALLED"]),
        (9000, False, None, ["interrupted"]),
    ],
)
def test_a_running_step_line_turns_at_two_and_ten_minutes_and_at_the_end_of_the_run(
    silence, run_is_live, owner_alive, markers
):
    [activity] = activity_module.step_activities(twice_run_worker_rows())
    now = activity.last_event_at + silence
    line = liveness_module.activity_line(activity, now, run_is_live, owner_alive)
    assert [word for word in VERDICT_MARKERS if word in line] == markers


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

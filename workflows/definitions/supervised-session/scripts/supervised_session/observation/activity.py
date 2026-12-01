import json
from dataclasses import dataclass
from pathlib import Path

from supervised_session.observation.redaction import clip, one_line
from supervised_session.observation.rendering import (
    EVENT_RENDERERS,
    event_of,
    render_row,
    row_time,
)

LAST_ACTION_LIMIT = 100
RUNNING = "running"
SKIPPED = "skipped"
NODE_END_STATES = {
    "node_complete": "completed",
    "node_error": "failed",
    "node_skipped": SKIPPED,
}
STATE_MARKS = {RUNNING: "⟳", "completed": "✓", "failed": "✗", SKIPPED: "·"}
LOOP_GROUP = "laps"
ACTION_EVENT_TYPES = frozenset(
    {"tool_call", "agent_message_chunk", "agent_thought_chunk", "warning", "subtask"}
)


@dataclass(frozen=True)
class StepActivity:
    step: str
    state: str
    started_at: float
    last_event_at: float
    tool_calls: int
    open_tool_calls: tuple[str, ...]
    last_action: str
    cost: float | None
    longest_gap: float


def read_rows(transcript_paths: list[str]) -> list[dict]:
    rows = []
    for transcript_path in transcript_paths:
        path = Path(transcript_path)
        if not path.exists():
            continue
        for line in path.read_text().splitlines():
            if line.strip():
                rows.append(json.loads(line))
    return rows


def current_invocation(step_rows: list[dict]) -> list[dict]:
    starts = [
        index for index, row in enumerate(step_rows) if row.get("type") == "node_start"
    ]
    if not starts:
        return step_rows
    return [row for row in step_rows[starts[-1] :] if row.get("type") != "node_skipped"]


def short_step(step: str) -> str:
    return step.rsplit(".", 1)[-1]


def is_loop_bookkeeping(step: str) -> bool:
    return step == LOOP_GROUP or step.startswith(f"{LOOP_GROUP}-iteration-")


def rows_by_step(rows: list[dict]) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = {}
    for row in rows:
        step = short_step(row.get("step") or "")
        if step and not is_loop_bookkeeping(step):
            grouped.setdefault(step, []).append(row)
    return grouped


def step_state(invocation: list[dict]) -> str:
    ends = [
        NODE_END_STATES[row["type"]]
        for row in invocation
        if row.get("type") in NODE_END_STATES
    ]
    return ends[-1] if ends else RUNNING


def is_action(row: dict) -> bool:
    return (
        event_of(row).get("type") in ACTION_EVENT_TYPES
        or row.get("type") == "exec_output"
    )


def last_action(invocation: list[dict]) -> str:
    actions = [render_row(row) for row in invocation if is_action(row)]
    return clip(actions[-1], LAST_ACTION_LIMIT) if actions else ""


def starts_call(event: dict) -> bool:
    return event.get("type") == "tool_call" or (
        event.get("type") == "subtask" and event.get("status") == "started"
    )


def ends_call(event: dict) -> bool:
    return event.get("type") == "tool_call_update" or (
        event.get("type") == "subtask" and event.get("status") != "started"
    )


def call_identifier(event: dict) -> str | None:
    return event.get("toolCallId") or event.get("taskId")


def open_tool_calls(invocation: list[dict]) -> tuple[str, ...]:
    events = [event_of(row) for row in invocation]
    closed = {call_identifier(event) for event in events if ends_call(event)}
    return tuple(
        one_line(EVENT_RENDERERS[event["type"]](event), LAST_ACTION_LIMIT)
        for event in events
        if starts_call(event) and call_identifier(event) not in closed
    )


def longest_gap(times: list[float]) -> float:
    return max(
        (later - earlier for earlier, later in zip(times, times[1:], strict=False)),
        default=0.0,
    )


def step_cost(step_rows: list[dict]) -> float | None:
    costs = [row["cost_usd"] for row in step_rows if row.get("cost_usd") is not None]
    return sum(costs) if costs else None


def step_activity(step: str, step_rows: list[dict]) -> StepActivity:
    invocation = current_invocation(step_rows)
    times = [row_time(row) for row in invocation]
    return StepActivity(
        step=step,
        state=step_state(invocation),
        started_at=times[0],
        last_event_at=times[-1],
        tool_calls=len([row for row in invocation if starts_call(event_of(row))]),
        open_tool_calls=open_tool_calls(invocation),
        last_action=last_action(invocation),
        cost=step_cost(step_rows),
        longest_gap=longest_gap(times),
    )


def step_activities(rows: list[dict]) -> list[StepActivity]:
    return [
        step_activity(step, step_rows) for step, step_rows in rows_by_step(rows).items()
    ]


def total_cost(rows: list[dict]) -> float | None:
    return step_cost([row for row in rows if row.get("step")])


def invocation_rows(rows: list[dict], step: str) -> list[dict]:
    return current_invocation(rows_by_step(rows).get(step, []))

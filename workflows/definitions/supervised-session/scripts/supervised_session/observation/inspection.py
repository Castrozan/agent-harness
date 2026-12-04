from pathlib import Path

from supervised_session.board import BoardError, live_tasks
from supervised_session.card import (
    TASK_MARKS,
    final_check_lines,
    lane_step,
    unanswered_questions,
)
from supervised_session.card_sections import (
    decision_lines,
    limit_lines,
    needs_you_lines,
    titled,
)
from supervised_session.check_logs import read_check_log
from supervised_session.observation.activity import (
    SKIPPED,
    invocation_rows,
    short_step,
    total_cost,
)
from supervised_session.observation.changes import change_lines
from supervised_session.observation.observed import Observation
from supervised_session.observation.redaction import (
    format_duration,
    one_line,
    redact,
)
from supervised_session.observation.rendering import render_event_lines

PLAN_STEP = "plan"


def header_lines(observation: Observation) -> list[str]:
    run = observation.run
    elapsed = (run.get("ended_at") or observation.now) - run["first_launched_at"]
    cost = total_cost(observation.rows)
    spend = "spend not reported yet" if cost is None else f"spend ${cost:.2f}"
    error = [f"ERROR {redact(run['error'])}"] if run.get("error") else []
    return [
        f"◆ INSPECT · run {run['run_id']} · {run['status']}"
        f" · {format_duration(elapsed)} · {spend}",
        *error,
    ]


def step_lines(observation: Observation) -> list[str]:
    return titled(
        "STEPS",
        [
            f"  {observation.line_for(activity)}"
            for activity in observation.activities
            if activity.state != SKIPPED
        ],
    )


def lane_placement(observation: Observation, task: dict) -> str:
    if task["state"] != "working":
        return ""
    lane = lane_step(observation.lanes, task["id"])
    return f" · lane {lane}" if lane else ""


def task_summary_lines(observation: Observation, task: dict) -> list[str]:
    return [
        f"  {TASK_MARKS[task['state']]} {task['id']} {task['title']} · {task['state']}"
        f" · attempts {task['attempts']}{lane_placement(observation, task)}",
        f"      files: {', '.join(task['files']) or 'any'}",
        f"      check: {task['check'] or 'none'}",
        *([f"      result: {one_line(task['note'])}"] if task["note"] else []),
    ]


def board_lines(observation: Observation, events: int) -> list[str]:
    board = observation.board
    if board is None:
        waiting = (
            "no board yet: the planner is still working"
            if observation.run_is_live
            else "no board: the run ended before a plan existed"
        )
        return [
            waiting,
            *render_event_lines(invocation_rows(observation.rows, PLAN_STEP), events),
        ]
    unanswered = unanswered_questions(board, [])
    return [
        f"BOARD lap {board['lap']}",
        *(
            line
            for task in live_tasks(board)
            for line in task_summary_lines(observation, task)
        ),
        *final_check_lines(observation.phase),
        *needs_you_lines(unanswered),
        *decision_lines(board),
        *limit_lines(board),
    ]


def overview_lines(observation: Observation, events: int) -> list[str]:
    return [
        *header_lines(observation),
        *step_lines(observation),
        *board_lines(observation, events),
    ]


def task_lines(observation: Observation, task: dict, events: int) -> list[str]:
    step = lane_step(observation.lanes, task["id"])
    check_log = read_check_log(observation.state_directory, task["id"])
    return [
        f"◆ TASK {task['id']} {task['title']}",
        f"state: {task['state']} · attempts {task['attempts']}"
        f" · depends on {', '.join(task['depends_on']) or 'nothing'}",
        f"files: {', '.join(task['files']) or 'any'}",
        f"check: {task['check'] or 'none'}",
        f"task file: {observation.state_directory / 'tasks' / (task['id'] + '.md')}",
        *titled("RESULT", [f"  {redact(line)}" for line in task["note"].splitlines()]),
        "BRIEF",
        *(f"  {redact(line)}" for line in task["brief"].splitlines()),
        *titled("CHECK OUTPUT", [redact(line) for line in check_log.splitlines()]),
        "CHANGES since the run's baseline",
        *change_lines(
            Path(observation.record["root"]),
            observation.record.get("baseline_commit", ""),
            task["files"],
        ),
        *(step_event_lines(observation, step, events) if step else []),
    ]


def step_event_lines(observation: Observation, step: str, events: int) -> list[str]:
    activity = next(
        (entry for entry in observation.activities if entry.step == step), None
    )
    if activity is None:
        return []
    open_calls = [f"  open: {call}" for call in activity.open_tool_calls]
    return [
        f"◆ STEP {observation.line_for(activity)}",
        *open_calls,
        *render_event_lines(invocation_rows(observation.rows, step), events),
    ]


def find_task_by_subject(board: dict | None, subject: str) -> dict | None:
    tasks = live_tasks(board) if board else []
    return next((task for task in tasks if task["id"].lower() == subject.lower()), None)


def unknown_subject(observation: Observation, subject: str) -> BoardError:
    tasks = [task["id"] for task in live_tasks(observation.board or {"tasks": []})]
    steps = [activity.step for activity in observation.activities]
    return BoardError(
        f"nothing here is called {subject}; tasks: {', '.join(tasks) or 'none'};"
        f" steps: {', '.join(steps) or 'none'}"
    )


def inspect(observation: Observation, subject: str, events: int) -> str:
    if not subject:
        return "\n".join(overview_lines(observation, events))
    task = find_task_by_subject(observation.board, subject)
    if task is not None:
        return "\n".join(task_lines(observation, task, events))
    lines = step_event_lines(observation, short_step(subject), events)
    if not lines:
        raise unknown_subject(observation, subject)
    return "\n".join(lines)

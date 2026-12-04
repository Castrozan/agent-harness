from dataclasses import dataclass, field

from supervised_session.board import (
    DONE,
    FAILED,
    READY,
    WAITING_OWNER,
    WORKING,
    live_tasks,
    open_questions,
    summarize,
)

from supervised_session.card_sections import (
    decision_lines,
    limit_lines,
    needs_you_lines,
    received_lines,
)
from supervised_session.observation.redaction import format_duration, redact

TASK_MARKS = {DONE: "✓", WORKING: "⟳", READY: "·", WAITING_OWNER: "?", FAILED: "✗"}

PLANNING_STEPS = ("plan", "replan")

HEADLINES = {
    "discovering": "DISCOVERING",
    "planning": "PLANNING",
    "working": "WORKING",
    "replanning": "REPLANNING after your change of direction",
    "asking": "WAITING ON YOU",
    "done": "DONE",
    "failed": "RUN FAILED",
    "stopped": "STOPPED",
}


def render_final_check(final_check: dict) -> str:
    if final_check["passed"] is None:
        return f"FINAL CHECK not run: {final_check['verdict']}"
    outcome = "green" if final_check["passed"] else "RED"
    return f"FINAL CHECK {outcome}: {final_check['verdict']}"


def lane_step(lanes: list[str], task_id: str) -> str:
    return f"work_{lanes.index(task_id) + 1}" if task_id in lanes else ""


def render_open_task(
    task: dict, questions_by_task: dict[str, str], lane_activity: str
) -> str:
    detail = {
        WORKING: f"in lane {lane_activity}" if lane_activity else "in a lane now",
        READY: "queued"
        + (f" after {', '.join(task['depends_on'])}" if task["depends_on"] else ""),
        WAITING_OWNER: f"waits on {questions_by_task[task['id']]}"
        if task["id"] in questions_by_task
        else "answer received, resumes at the next lap",
        FAILED: task["note"][:160],
    }[task["state"]]
    return f"  {TASK_MARKS[task['state']]} {task['id']} {task['title']}: {detail}"


def render_graph(
    board: dict, phase: dict, unanswered: list[dict], activity: dict[str, str]
) -> list[str]:
    phase_name = phase.get("phase", "discovering")
    planned = "✓" if board["tasks"] else ("⟳" if phase_name == "planning" else "·")
    marks = " ".join(
        f"{task['id']}{TASK_MARKS[task['state']]}" for task in live_tasks(board)
    )
    reported = "✓" if phase_name == "done" else "·"
    spine = f"discover ✓ → plan {planned} → loop lap {board['lap']} [ {marks or '·'} ] → report {reported}"
    questions_by_task = {question["task"]: question["id"] for question in unanswered}
    unfinished = [task for task in live_tasks(board) if task["state"] != DONE]
    lanes = phase.get("lanes", [])
    return [
        spine,
        *role_activity_lines(activity),
        *(
            render_open_task(
                task, questions_by_task, activity.get(lane_step(lanes, task["id"]), "")
            )
            for task in unfinished
        ),
    ]


def role_activity_lines(activity: dict[str, str]) -> list[str]:
    return [f"  {activity[step]}" for step in PLANNING_STEPS if step in activity]


def unanswered_questions(board: dict, unread_inbox: list[dict]) -> list[dict]:
    answered = {
        entry["question"].lower() for entry in unread_inbox if entry["kind"] == "answer"
    }
    return [
        question
        for question in open_questions(board)
        if question["id"].lower() not in answered
    ]


def final_check_lines(phase: dict) -> list[str]:
    final_check = phase.get("final_check")
    return [render_final_check(final_check)] if final_check else []


def unverified_lines(board: dict) -> list[str]:
    identifiers = [
        task["id"]
        for task in live_tasks(board)
        if task["state"] == DONE and task["unverified"]
    ]
    return [f"UNVERIFIED (no check): {', '.join(identifiers)}"] if identifiers else []


def error_lines(run: dict) -> list[str]:
    return [f"ERROR {redact(run['error'])[:300]}"] if run.get("error") else []


def header_line(board: dict, headline: str, run: dict) -> str:
    summary = summarize(board)
    cost = f" · ${run['cost']:.2f}" if run.get("cost") is not None else ""
    return (
        f"◆ SUPERVISED SESSION · {headline} · {summary['done']}/{summary['total']} tasks"
        f" · {format_duration(run.get('elapsed', 0))}{cost}"
    )


def role_lines(roles: list[dict]) -> list[str]:
    if not roles:
        return []
    return [
        "models: "
        + " · ".join(
            f"{role['role']} {role['provider']}/{role['model']} {role['effort']}"
            for role in roles
        )
    ]


@dataclass(frozen=True)
class CardInputs:
    board: dict | None
    phase: dict
    run: dict
    unread_inbox: list[dict]
    roles: list[dict]
    activity: dict[str, str] = field(default_factory=dict)


def render_card(inputs: CardInputs) -> str:
    board, phase, run = inputs.board, inputs.phase, inputs.run
    phase_name = phase.get("phase", "discovering")
    headline = HEADLINES.get(phase_name, phase_name.upper())
    if board is None:
        return "\n".join(
            [
                f"◆ SUPERVISED SESSION · {headline} · {format_duration(run.get('elapsed', 0))}",
                *role_lines(inputs.roles),
                *role_activity_lines(inputs.activity),
                *error_lines(run),
            ]
        )
    unanswered = unanswered_questions(board, inputs.unread_inbox)
    return "\n".join(
        [
            header_line(board, headline, run),
            f"goal: {board['goal'][:140]}",
            *role_lines(inputs.roles),
            *render_graph(board, phase, unanswered, inputs.activity),
            *final_check_lines(phase),
            *unverified_lines(board),
            *needs_you_lines(unanswered),
            *decision_lines(board),
            *limit_lines(board),
            *received_lines(board, inputs.unread_inbox),
            *error_lines(run),
        ]
    )

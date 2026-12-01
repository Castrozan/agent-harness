from supervised_session.board import (
    DONE,
    FAILED,
    READY,
    WAITING_OWNER,
    WORKING,
    live_tasks,
    open_questions,
    pending_steering,
    summarize,
)

TASK_MARKS = {DONE: "✓", WORKING: "⟳", READY: "·", WAITING_OWNER: "?", FAILED: "✗"}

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


def format_elapsed(seconds: float) -> str:
    minutes, remainder = divmod(int(seconds), 60)
    return f"{minutes}m{remainder:02d}s"


def render_question(question: dict) -> list[str]:
    lines = [f"  {question['id']} ({question['task']}) {question['question']}"]
    if question["options"]:
        lines.append("     options: " + " | ".join(question["options"]))
    if question["recommendation"]:
        lines.append(
            f"     recommended: {question['recommendation']}. {question['why']}".rstrip()
        )
    return lines


def render_final_check(final_check: dict) -> str:
    if final_check["passed"] is None:
        return f"FINAL CHECK not run: {final_check['verdict']}"
    outcome = "green" if final_check["passed"] else "RED"
    return f"FINAL CHECK {outcome}: {final_check['verdict']}"


def render_open_task(task: dict, questions_by_task: dict[str, str]) -> str:
    detail = {
        WORKING: "in a lane now",
        READY: "queued"
        + (f" after {', '.join(task['depends_on'])}" if task["depends_on"] else ""),
        WAITING_OWNER: f"waits on {questions_by_task[task['id']]}"
        if task["id"] in questions_by_task
        else "answer received, resumes at the next lap",
        FAILED: task["note"][:160],
    }[task["state"]]
    return f"  {TASK_MARKS[task['state']]} {task['id']} {task['title']}: {detail}"


def render_graph(board: dict, phase_name: str, unanswered: list[dict]) -> list[str]:
    planned = "✓" if board["tasks"] else ("⟳" if phase_name == "planning" else "·")
    marks = " ".join(
        f"{task['id']}{TASK_MARKS[task['state']]}" for task in live_tasks(board)
    )
    reported = "✓" if phase_name == "done" else "·"
    spine = f"discover ✓ → plan {planned} → loop lap {board['lap']} [ {marks or '·'} ] → report {reported}"
    questions_by_task = {question["task"]: question["id"] for question in unanswered}
    unfinished = [task for task in live_tasks(board) if task["state"] != DONE]
    return [spine, *(render_open_task(task, questions_by_task) for task in unfinished)]


def titled(title: str, lines: list[str]) -> list[str]:
    return [title, *lines] if lines else []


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


def needs_you_lines(unanswered: list[dict]) -> list[str]:
    return titled(
        "NEEDS YOU",
        [line for question in unanswered for line in render_question(question)],
    )


def decision_lines(board: dict) -> list[str]:
    return titled(
        "DECIDED FOR YOU",
        [
            f"  {decision['task']} {decision['decision']} ({decision['rule']})".rstrip()
            for decision in board["decisions"]
        ],
    )


def limit_lines(board: dict) -> list[str]:
    return titled(
        "AT A LIMIT, yours to do",
        [f"  {limit['what']} ({limit['rule']})" for limit in board["limits"]],
    )


def received_lines(board: dict, unread_inbox: list[dict]) -> list[str]:
    return titled(
        "RECEIVED, applies at the next lap",
        [
            f"  {entry.get('kind', 'steer')}: {entry['text'][:120]}"
            for entry in [*pending_steering(board), *unread_inbox]
        ],
    )


def error_lines(run: dict) -> list[str]:
    return [f"ERROR {run['error'][:300]}"] if run.get("error") else []


def header_line(board: dict, headline: str, run: dict) -> str:
    summary = summarize(board)
    cost = f" · ${run['cost']:.2f}" if run.get("cost") is not None else ""
    return (
        f"◆ SUPERVISED SESSION · {headline} · {summary['done']}/{summary['total']} tasks"
        f" · {format_elapsed(run.get('elapsed', 0))}{cost}"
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


def render_card(
    board: dict | None,
    phase: dict,
    run: dict,
    unread_inbox: list[dict],
    roles: list[dict],
) -> str:
    phase_name = phase.get("phase", "discovering")
    headline = HEADLINES.get(phase_name, phase_name.upper())
    if board is None:
        return "\n".join(
            [
                f"◆ SUPERVISED SESSION · {headline} · {format_elapsed(run.get('elapsed', 0))}",
                *role_lines(roles),
            ]
        )
    unanswered = unanswered_questions(board, unread_inbox)
    return "\n".join(
        [
            header_line(board, headline, run),
            f"goal: {board['goal'][:140]}",
            *role_lines(roles),
            *render_graph(board, phase_name, unanswered),
            *final_check_lines(phase),
            *unverified_lines(board),
            *needs_you_lines(unanswered),
            *decision_lines(board),
            *limit_lines(board),
            *received_lines(board, unread_inbox),
            *error_lines(run),
        ]
    )

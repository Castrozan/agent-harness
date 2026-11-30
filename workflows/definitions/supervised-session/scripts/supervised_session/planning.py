from supervised_session.board import (
    DONE,
    DROPPED,
    FAILED,
    MAXIMUM_TASKS,
    READY,
    WAITING_OWNER,
    BoardError,
    find_task,
    live_tasks,
    next_identifier,
)

FORBIDDEN_CHECK_SYMBOLS = ";|&`$<>"


def normalize_check(check: str) -> str:
    cleaned = " ".join(check.split())
    if any(symbol in cleaned for symbol in FORBIDDEN_CHECK_SYMBOLS):
        raise BoardError(f"check must be one plain command, got: {check}")
    return cleaned


def check_or_suite_check(board: dict, check: str) -> str:
    try:
        return normalize_check(check) or board["suite_check"]
    except BoardError:
        return board["suite_check"]


def add_task(board: dict, planned: dict) -> dict:
    if len(live_tasks(board)) >= MAXIMUM_TASKS:
        raise BoardError(f"the board holds at most {MAXIMUM_TASKS} live tasks")
    task = {
        "id": next_identifier(board["tasks"], "T"),
        "title": planned["title"].strip(),
        "brief": planned["brief"].strip(),
        "files": sorted(set(planned.get("files", []))),
        "check": check_or_suite_check(board, planned.get("check", "")),
        "depends_on": [],
        "state": READY,
        "attempts": 0,
        "note": "",
        "unverified": False,
    }
    board["tasks"].append(task)
    return task


def add_question(board: dict, task: dict, asked: dict, raised_by: str) -> dict:
    question = {
        "id": next_identifier(board["questions"], "Q"),
        "task": task["id"],
        "question": asked["question"].strip(),
        "options": [
            option.strip() for option in asked.get("options", []) if option.strip()
        ],
        "recommendation": asked.get("recommendation", "").strip(),
        "why": asked.get("why", "").strip(),
        "raised_by": raised_by,
        "answer": None,
    }
    board["questions"].append(question)
    task["state"] = WAITING_OWNER
    return question


def reject_dependency_cycles(board: dict) -> None:
    dependencies = {task["id"]: set(task["depends_on"]) for task in board["tasks"]}
    resolved: set[str] = set()
    while len(resolved) < len(dependencies):
        free = [
            name
            for name, needs in dependencies.items()
            if name not in resolved and needs <= resolved
        ]
        if not free:
            raise BoardError("task dependencies form a cycle")
        resolved.update(free)


def create_tasks(
    board: dict, planned_tasks: list[dict], aliases: dict[str, str]
) -> list[tuple[dict, dict]]:
    created = []
    for planned in planned_tasks:
        task = add_task(board, planned)
        aliases[planned.get("id") or task["id"]] = task["id"]
        created.append((planned, task))
    return created


def link_tasks(
    board: dict, created: list[tuple[dict, dict]], aliases: dict[str, str]
) -> None:
    for planned, task in created:
        task["depends_on"] = [
            aliases[alias]
            for alias in planned.get("depends_on", [])
            if alias in aliases
        ]
        if planned.get("question", {}).get("question"):
            add_question(board, task, planned["question"], "plan")


def record_decisions(
    board: dict, decisions: list[dict], aliases: dict[str, str]
) -> None:
    for decision in decisions:
        board["decisions"].append(
            {
                "task": aliases.get(decision.get("task", ""), ""),
                "decision": decision["decision"].strip(),
                "rule": decision.get("rule", "").strip(),
            }
        )


def record_limits(board: dict, limits: list[dict]) -> None:
    for limit in limits:
        board["limits"].append(
            {"what": limit["what"].strip(), "rule": limit.get("rule", "").strip()}
        )


def merge_plan(board: dict, plan: dict) -> None:
    aliases = {task["id"]: task["id"] for task in board["tasks"]}
    created = create_tasks(board, plan.get("tasks", []), aliases)
    link_tasks(board, created, aliases)
    record_decisions(board, plan.get("decisions", []), aliases)
    record_limits(board, plan.get("limits", []))
    reject_dependency_cycles(board)


def forget_decisions(board: dict, task_id: str) -> None:
    board["decisions"] = [
        decision for decision in board["decisions"] if decision["task"] != task_id
    ]


def drop_task(board: dict, task_id: str) -> None:
    task = find_task(board, task_id)
    if task["state"] == DONE:
        return
    task["state"] = DROPPED
    forget_decisions(board, task_id)
    for question in board["questions"]:
        if question["task"] == task_id and question["answer"] is None:
            question["answer"] = "dropped by a change of direction"


def revise_task(board: dict, revision: dict) -> None:
    task = find_task(board, revision["id"])
    task["brief"] = revision["brief"].strip()
    forget_decisions(board, task["id"])
    if revision.get("title"):
        task["title"] = revision["title"].strip()
    if revision.get("check"):
        task["check"] = check_or_suite_check(board, revision["check"])
    if revision.get("files"):
        task["files"] = sorted(set(revision["files"]))
    if task["state"] in (DONE, FAILED):
        task["state"] = READY
        task["attempts"] = 0


def apply_replan(board: dict, patch: dict) -> None:
    for task_id in patch.get("drop", []):
        drop_task(board, task_id)
    for revision in patch.get("revise", []):
        revise_task(board, revision)
    merge_plan(
        board,
        {
            "tasks": patch.get("add", []),
            "decisions": patch.get("decisions", []),
            "limits": patch.get("limits", []),
        },
    )
    for entry in board["steering"]:
        entry["applied"] = True

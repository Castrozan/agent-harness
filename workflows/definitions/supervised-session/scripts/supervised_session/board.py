import json
import re
from collections.abc import Mapping
from pathlib import Path

MAXIMUM_TASKS = 24
MAXIMUM_ATTEMPTS = 2
MAXIMUM_LANES = 5

READY = "ready"
WORKING = "working"
DONE = "done"
FAILED = "failed"
WAITING_OWNER = "waiting_owner"
DROPPED = "dropped"

NO_SESSION = "No session here yet. Use start."
SESSION_VARIABLES = ("CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID")
SESSION_KEY_PATTERN = re.compile(r"[A-Za-z0-9_-]+")


class BoardError(ValueError):
    pass


def resolve_session_key(requested: str, environment: Mapping[str, str]) -> str:
    key = requested or next(
        (environment[name] for name in SESSION_VARIABLES if environment.get(name)),
        "",
    )
    if not key:
        raise SystemExit("cannot tell which session is calling: pass --session <id>")
    if not SESSION_KEY_PATTERN.fullmatch(key):
        raise SystemExit(f"session id {key!r} may hold only letters, digits, _ and -")
    return key


def state_directory_for(session_key: str, environment: Mapping[str, str]) -> Path:
    state_home = environment.get("XDG_STATE_HOME") or str(
        Path.home() / ".local" / "state"
    )
    return Path(state_home) / "dotfiles" / "supervised-session" / session_key


def load_record(state_directory: Path) -> dict:
    return json.loads((state_directory / "session.json").read_text())


def save_record(state_directory: Path, record: dict) -> None:
    state_directory.mkdir(parents=True, exist_ok=True)
    (state_directory / "session.json").write_text(json.dumps(record))


def empty_board(goal: str, suite_check: str = "") -> dict:
    return {
        "goal": goal,
        "suite_check": suite_check,
        "tasks": [],
        "questions": [],
        "decisions": [],
        "limits": [],
        "steering": [],
        "inbox_cursor": 0,
        "lap": 0,
    }


def load_board(state_directory: Path) -> dict | None:
    path = state_directory / "board.json"
    if not path.exists():
        return None
    return json.loads(path.read_text())


def save_board(state_directory: Path, board: dict) -> None:
    state_directory.mkdir(parents=True, exist_ok=True)
    temporary = state_directory / "board.json.tmp"
    temporary.write_text(json.dumps(board, indent=2))
    temporary.replace(state_directory / "board.json")


def find_task(board: dict, task_id: str) -> dict:
    for task in board["tasks"]:
        if task["id"] == task_id:
            return task
    raise BoardError(f"unknown task {task_id}")


def find_question(board: dict, question_id: str) -> dict:
    for question in board["questions"]:
        if question["id"].lower() == question_id.lower():
            return question
    raise BoardError(f"unknown question {question_id}")


def next_identifier(existing: list[dict], prefix: str) -> str:
    numbers = [
        int(entry["id"][len(prefix) :])
        for entry in existing
        if entry["id"][len(prefix) :].isdigit()
    ]
    return f"{prefix}{max(numbers, default=0) + 1}"


def live_tasks(board: dict) -> list[dict]:
    return [task for task in board["tasks"] if task["state"] != DROPPED]


def pending_steering(board: dict) -> list[dict]:
    return [entry for entry in board["steering"] if not entry["applied"]]


def open_questions(board: dict) -> list[dict]:
    return [question for question in board["questions"] if question["answer"] is None]


def summarize(board: dict) -> dict:
    tasks = live_tasks(board)
    return {
        "total": len(tasks),
        "done": len([task for task in tasks if task["state"] == DONE]),
        "failed": len([task for task in tasks if task["state"] == FAILED]),
        "questions": len(open_questions(board)),
    }

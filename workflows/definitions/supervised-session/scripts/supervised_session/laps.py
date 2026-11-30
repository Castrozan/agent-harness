import json
import time
from pathlib import Path

from supervised_session.board import (
    DONE,
    DROPPED,
    FAILED,
    MAXIMUM_ATTEMPTS,
    MAXIMUM_LANES,
    READY,
    WAITING_OWNER,
    WORKING,
    find_question,
    find_task,
    open_questions,
    pending_steering,
)
from supervised_session.planning import add_question


def read_inbox(state_directory: Path) -> list[dict]:
    path = state_directory / "inbox.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def append_inbox(state_directory: Path, entry: dict) -> None:
    state_directory.mkdir(parents=True, exist_ok=True)
    with (state_directory / "inbox.jsonl").open("a") as handle:
        handle.write(json.dumps(entry | {"at": time.time()}) + "\n")


def record_answer(board: dict, question_id: str, text: str) -> None:
    question = find_question(board, question_id)
    question["answer"] = text
    task = find_task(board, question["task"])
    if task["state"] != WAITING_OWNER:
        return
    task["brief"] += (
        f"\n\nThe owner was asked: {question['question']}\nThe owner answered: {text}"
    )
    task["state"] = READY
    task["attempts"] = 0


def absorb_inbox(board: dict, inbox: list[dict]) -> None:
    for entry in inbox[board["inbox_cursor"] :]:
        if entry["kind"] == "steer":
            board["steering"].append(
                {"text": entry["text"], "at": entry["at"], "applied": False}
            )
        if entry["kind"] == "answer":
            record_answer(board, entry["question"], entry["text"])
    board["inbox_cursor"] = len(inbox)


def runnable_tasks(board: dict) -> list[dict]:
    finished = {
        task["id"] for task in board["tasks"] if task["state"] in (DONE, DROPPED)
    }
    return [
        task
        for task in board["tasks"]
        if task["state"] == READY and set(task["depends_on"]) <= finished
    ]


def exclusive_lane(chosen: list[dict], task: dict) -> list[dict]:
    return chosen or [task]


def choose_lanes(board: dict) -> list[dict]:
    chosen: list[dict] = []
    claimed_files: set[str] = set()
    for task in runnable_tasks(board):
        files = set(task["files"])
        if not files:
            return exclusive_lane(chosen, task)
        if not files & claimed_files:
            chosen.append(task)
            claimed_files |= files
        if len(chosen) == MAXIMUM_LANES:
            return chosen
    return chosen


def requeue_interrupted(board: dict) -> None:
    for task in board["tasks"]:
        if task["state"] == WORKING:
            task["state"] = READY


def start_lanes(lanes: list[dict]) -> dict:
    for task in lanes:
        task["state"] = WORKING
    return {"mode": "work", "lanes": [task["id"] for task in lanes]}


def pick(board: dict) -> dict:
    board["lap"] += 1
    requeue_interrupted(board)
    if pending_steering(board):
        return {"mode": "replan", "lanes": []}
    lanes = choose_lanes(board)
    if lanes:
        return start_lanes(lanes)
    if open_questions(board):
        return {"mode": "ask", "lanes": []}
    return {"mode": "done", "lanes": []}


def record_work(
    board: dict,
    task_id: str,
    worker_result: dict,
    check_passed: bool,
    check_output: str,
) -> None:
    task = find_task(board, task_id)
    task["attempts"] += 1
    task["note"] = worker_result.get("summary", "").strip()
    if (
        worker_result.get("status") == "blocked"
        and worker_result.get("question", "").strip()
    ):
        add_question(board, task, {"question": worker_result["question"]}, "worker")
        return
    if check_passed:
        task["state"] = DONE
        task["unverified"] = not task["check"]
        return
    if task["attempts"] >= MAXIMUM_ATTEMPTS:
        task["state"] = FAILED
        task["note"] = (
            f"check still failing after {task['attempts']} attempts: {check_output[-300:]}"
        )
        return
    task["state"] = READY
    task["brief"] += (
        f"\n\nA previous attempt failed its check with:\n{check_output[-1200:]}"
    )

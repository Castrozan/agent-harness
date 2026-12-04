import json
import sys
import time
from pathlib import Path

from supervised_session.board import (
    MAXIMUM_LANES,
    empty_board,
    find_task,
    load_board,
    load_record,
    open_questions,
    pending_steering,
    save_board,
)
from supervised_session.check_logs import FINAL_CHECK_LOG, CheckOutcome, write_check_log
from supervised_session.discovery import (
    LANE_CHECK_TIMEOUT_SECONDS,
    WHOLE_CHECK_TIMEOUT_SECONDS,
    build_context,
    run_check,
)
from supervised_session.laps import absorb_inbox, pick, read_inbox, record_work
from supervised_session.planning import apply_replan, merge_plan

NO_FINAL_CHECK_VERDICT = "no check given"


def write_phase(
    state_directory: Path, phase: str, lanes: list[str] | None = None
) -> None:
    state_directory.mkdir(parents=True, exist_ok=True)
    document = {"phase": phase, "lanes": lanes or [], "at": time.time()}
    (state_directory / "phase.json").write_text(json.dumps(document))


def parse_json_or_empty(text: str) -> dict:
    try:
        parsed = json.loads(text) if text.strip() else {}
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def describe_check(check: str) -> str:
    return f"`{check}`" if check else "none, stop once the change is complete"


def write_task_file(state_directory: Path, root: Path, task: dict) -> str:
    directory = state_directory / "tasks"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{task['id']}.md"
    path.write_text(
        f"# {task['id']}: {task['title']}\n\n{task['brief']}\n\n"
        f"Project root, where every path below starts and every command runs: {root}\n"
        f"Files you may edit: {', '.join(task['files']) or 'only what the task needs'}\n"
        f"Your check: {describe_check(task['check'])}\n"
    )
    return str(path)


def write_replan_request(state_directory: Path, board: dict) -> str:
    tasks = [
        {
            key: task[key]
            for key in ("id", "title", "state", "files", "check", "depends_on", "brief")
        }
        for task in board["tasks"]
    ]
    path = state_directory / "replan.md"
    path.write_text(
        "## The owner's change of direction\n\n"
        + "\n\n".join(entry["text"] for entry in pending_steering(board))
        + f"\n\n## Goal\n\n{board['goal']}\n\n## Board\n\n```json\n{json.dumps(tasks, indent=1)}\n```\n"
    )
    return str(path)


def discover(state_directory: Path, root: Path, check: str) -> dict:
    if load_board(state_directory) is not None:
        write_phase(state_directory, "working")
        return {"has_board": "yes", "context_path": ""}
    write_phase(state_directory, "discovering")
    state_directory.mkdir(parents=True, exist_ok=True)
    context_path = state_directory / "context.md"
    context_path.write_text(build_context(root, check))
    write_phase(state_directory, "planning")
    return {"has_board": "no", "context_path": str(context_path)}


def compile_plan(
    state_directory: Path, goal: str, plan_text: str, suite_check: str
) -> dict:
    board = load_board(state_directory)
    if board is None:
        board = empty_board(goal, suite_check)
        merge_plan(board, parse_json_or_empty(plan_text))
        save_board(state_directory, board)
    write_phase(state_directory, "working")
    return {"tasks": len(board["tasks"]), "questions": len(open_questions(board))}


def pick_lap(state_directory: Path, root: Path) -> dict:
    board = load_board(state_directory)
    absorb_inbox(board, read_inbox(state_directory))
    chosen = pick(board)
    lane_files = [
        write_task_file(state_directory, root, find_task(board, task_id))
        for task_id in chosen["lanes"]
    ]
    lane_files += [""] * (MAXIMUM_LANES - len(lane_files))
    replan_path = (
        write_replan_request(state_directory, board)
        if chosen["mode"] == "replan"
        else ""
    )
    (state_directory / "lanes.json").write_text(json.dumps(chosen["lanes"]))
    save_board(state_directory, board)
    phase = {
        "work": "working",
        "replan": "replanning",
        "ask": "asking",
        "done": "working",
    }[chosen["mode"]]
    write_phase(state_directory, phase, chosen["lanes"])
    asked = "; ".join(
        f"{question['id']}: {question['question']}"
        for question in open_questions(board)
    )
    return {
        "mode": chosen["mode"],
        **{f"lane_{number}": path for number, path in enumerate(lane_files, start=1)},
        "replan_path": replan_path,
        "attention": f"The session needs the owner. {asked}"[:900],
    }


def check_lap(state_directory: Path, root: Path, worker_outputs: list[str]) -> dict:
    board = load_board(state_directory)
    lanes = json.loads((state_directory / "lanes.json").read_text())
    passed_count = 0
    for task_id, worker_output in zip(lanes, worker_outputs, strict=False):
        task = find_task(board, task_id)
        passed, output = run_check(root, task["check"], LANE_CHECK_TIMEOUT_SECONDS)
        record_work(board, task_id, parse_json_or_empty(worker_output), passed, output)
        outcome = CheckOutcome(task["attempts"], passed, task["check"], output)
        write_check_log(state_directory, task_id, outcome)
        passed_count += int(passed)
    save_board(state_directory, board)
    return {"passed": passed_count, "failed": len(lanes) - passed_count}


def apply_replan_patch(state_directory: Path, patch_text: str) -> dict:
    board = load_board(state_directory)
    apply_replan(board, parse_json_or_empty(patch_text))
    save_board(state_directory, board)
    write_phase(state_directory, "working")
    return {"tasks": len(board["tasks"])}


def final_check_result(state_directory: Path, root: Path, check: str) -> dict:
    if not check:
        return {"passed": None, "verdict": NO_FINAL_CHECK_VERDICT}
    passed, output = run_check(root, check, WHOLE_CHECK_TIMEOUT_SECONDS)
    outcome = CheckOutcome(1, passed, check, output)
    write_check_log(state_directory, FINAL_CHECK_LOG, outcome)
    verdict = (output.strip().splitlines() or ["no output"])[-1]
    return {"passed": passed, "verdict": verdict}


def report(state_directory: Path, root: Path) -> dict:
    suite_check = load_board(state_directory)["suite_check"]
    final_check = final_check_result(state_directory, root, suite_check)
    document = {
        "phase": "done",
        "lanes": [],
        "at": time.time(),
        "final_check": final_check,
    }
    (state_directory / "phase.json").write_text(json.dumps(document))
    return {"finished": "yes", "final_check": final_check["verdict"]}


def main(arguments: list[str]) -> int:
    name, state_directory = arguments[0], Path(arguments[1])
    record = load_record(state_directory)
    root = Path(record["root"])
    rest = arguments[2:]
    handlers = {
        "discover": lambda: discover(state_directory, root, record["check"]),
        "compile": lambda: compile_plan(
            state_directory, rest[0], rest[1], record["check"]
        ),
        "pick": lambda: pick_lap(state_directory, root),
        "check": lambda: check_lap(state_directory, root, rest),
        "apply": lambda: apply_replan_patch(state_directory, rest[0]),
        "report": lambda: report(state_directory, root),
    }
    json.dump(handlers[name](), sys.stdout)
    return 0

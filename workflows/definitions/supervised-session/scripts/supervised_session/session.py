import json
import shutil
import subprocess
import time
from pathlib import Path

from archon_runs import TERMINAL_STATUSES
from supervised_session import archon
from supervised_session.board import (
    find_question,
    load_board,
    load_record,
    save_record,
)
from supervised_session.card import render_card
from supervised_session.laps import append_inbox, read_inbox
from supervised_session.planning import normalize_check

WAIT_TIMEOUT_SECONDS = 3300
NO_SESSION = "No session here yet. Use start."
FINISHED_CARD_MARKER = "finished-card-printed"
PHASE_OF_ENDED_STATUS = {"failed": "failed", "cancelled": "stopped"}
GIT_TIMEOUT_SECONDS = 30


def read_json(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def project_root() -> Path:
    completed = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=False,
        timeout=GIT_TIMEOUT_SECONDS,
    )
    return Path(completed.stdout.strip()) if completed.returncode == 0 else Path.cwd()


def root_of(state_directory: Path) -> Path:
    return Path(load_record(state_directory)["root"])


def save_run(state_directory: Path, run: dict) -> None:
    temporary = state_directory / "run.json.tmp"
    temporary.write_text(json.dumps(run))
    temporary.replace(state_directory / "run.json")


def launch_run(state_directory: Path) -> None:
    record = load_record(state_directory)
    run = read_json(state_directory / "run.json")
    run["run_id"] = archon.launch(
        Path(record["root"]), record["goal"], state_directory, record["provider"]
    )
    run.setdefault("first_launched_at", time.time())
    run.pop("ended_at", None)
    save_run(state_directory, run | {"status": "running", "error": ""})
    (state_directory / FINISHED_CARD_MARKER).unlink(missing_ok=True)


def observe_run(state_directory: Path, run: dict) -> dict:
    observed = archon.run_status(root_of(state_directory), run["run_id"])
    transcripts = run.get("transcripts", [])
    if observed["transcript"] and observed["transcript"] not in transcripts:
        transcripts = [*transcripts, observed["transcript"]]
    refreshed = run | {
        "status": observed["status"],
        "error": observed["error"],
        "transcripts": transcripts,
    }
    if refreshed["status"] in TERMINAL_STATUSES:
        refreshed["ended_at"] = time.time()
    return refreshed


def current_run(state_directory: Path) -> dict:
    run = read_json(state_directory / "run.json")
    if not run or run["status"] in TERMINAL_STATUSES:
        return run
    refreshed = observe_run(state_directory, run)
    if refreshed != run:
        save_run(state_directory, refreshed)
    return refreshed


def keep_running(state_directory: Path) -> str:
    run = current_run(state_directory)
    if run["status"] == "paused":
        archon.release_gate(
            root_of(state_directory),
            run["run_id"],
            "the owner replied; read the inbox",
        )
        return "released the gate"
    if run["status"] in TERMINAL_STATUSES:
        launch_run(state_directory)
        return "started a new lap run"
    return "queued for the next lap"


def start(state_directory: Path, goal: str, check: str, requested_provider: str) -> str:
    run = current_run(state_directory)
    if run and run["status"] not in TERMINAL_STATUSES:
        return "A run is already active here. Use steer to change its direction."
    shutil.rmtree(state_directory, ignore_errors=True)
    save_record(
        state_directory,
        {
            "root": str(project_root()),
            "goal": goal,
            "check": normalize_check(check),
            "provider": archon.resolve_run_provider(requested_provider),
        },
    )
    launch_run(state_directory)
    return "started"


def steer(state_directory: Path, text: str) -> str:
    if not current_run(state_directory):
        return NO_SESSION
    append_inbox(state_directory, {"kind": "steer", "text": text})
    return keep_running(state_directory)


def answer(state_directory: Path, question_id: str, text: str) -> str:
    board = load_board(state_directory)
    if board is None:
        return NO_SESSION
    question = find_question(board, question_id)
    append_inbox(
        state_directory, {"kind": "answer", "question": question["id"], "text": text}
    )
    return keep_running(state_directory)


def wait(state_directory: Path) -> str:
    run = current_run(state_directory)
    if run and run["status"] not in (*TERMINAL_STATUSES, "paused"):
        archon.wait_for_attention(
            root_of(state_directory), run["run_id"], WAIT_TIMEOUT_SECONDS
        )
    return ""


def stop(state_directory: Path) -> str:
    run = current_run(state_directory)
    if not run:
        return NO_SESSION
    if run["status"] in TERMINAL_STATUSES:
        return "The run has already ended."
    archon.stop_run(root_of(state_directory), run["run_id"])
    return "stopped"


def shown_phase(state_directory: Path, run: dict) -> dict:
    ended_phase = PHASE_OF_ENDED_STATUS.get(run["status"])
    if ended_phase:
        return {"phase": ended_phase}
    return read_json(state_directory / "phase.json")


def render_run(state_directory: Path, run: dict) -> str:
    board = load_board(state_directory)
    inbox = read_inbox(state_directory)
    unread = inbox[board["inbox_cursor"] :] if board else inbox
    summary = {
        "elapsed": (run.get("ended_at") or time.time()) - run["first_launched_at"],
        "error": run["error"],
        "cost": archon.transcript_cost(run["transcripts"]),
    }
    return render_card(board, shown_phase(state_directory, run), summary, unread)


def card(
    state_directory: Path, once_when_finished: bool = False, while_running: bool = False
) -> str:
    run = current_run(state_directory)
    if not run or (while_running and run["status"] in TERMINAL_STATUSES):
        return ""
    marker = state_directory / FINISHED_CARD_MARKER
    if once_when_finished and run["status"] in TERMINAL_STATUSES:
        if marker.exists():
            return ""
        marker.touch()
    return render_run(state_directory, run)

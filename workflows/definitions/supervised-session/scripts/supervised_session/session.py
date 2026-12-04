import shutil
import subprocess
import time
from pathlib import Path

from archon_runs import TERMINAL_STATUSES
from supervised_session import archon, roles
from supervised_session.board import (
    NO_SESSION,
    find_question,
    load_board,
    save_record,
)
from supervised_session.card import CardInputs, render_card
from supervised_session.laps import append_inbox, read_inbox
from supervised_session.observation import inspection
from supervised_session.observation.activity import total_cost
from supervised_session.observation.changes import head_commit
from supervised_session.observation.observed import (
    Observation,
    observe,
    running_activity_lines,
)
from supervised_session.planning import normalize_check
from supervised_session.runs import (
    FINISHED_CARD_MARKER,
    current_run,
    launch_run,
    read_json,
    root_of,
)

WAIT_TIMEOUT_SECONDS = 3300
PHASE_OF_ENDED_STATUS = {"failed": "failed", "cancelled": "stopped"}
GIT_TIMEOUT_SECONDS = 30


def project_root() -> Path:
    completed = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=False,
        timeout=GIT_TIMEOUT_SECONDS,
    )
    return Path(completed.stdout.strip()) if completed.returncode == 0 else Path.cwd()


def keep_running(state_directory: Path) -> str:
    run = current_run(state_directory)
    if run["status"] == "paused":
        archon.release_gate(
            root_of(state_directory), run["run_id"], "the owner replied; read the inbox"
        )
        return "released the gate"
    if run["status"] in TERMINAL_STATUSES:
        launch_run(state_directory)
        return "started a new lap run"
    return "queued for the next lap"


def start(
    state_directory: Path,
    goal: str,
    check: str,
    requested_provider: str,
    minimum_tier: str,
) -> str:
    run = current_run(state_directory)
    if run and run["status"] not in TERMINAL_STATUSES:
        return "A run is already active here. Use steer to change its direction."
    shutil.rmtree(state_directory, ignore_errors=True)
    provider = archon.resolve_run_provider(requested_provider)
    model_bindings = roles.model_bindings_for(minimum_tier)
    root = project_root()
    save_record(
        state_directory,
        {
            "root": str(root),
            "goal": goal,
            "check": normalize_check(check),
            "baseline_commit": head_commit(root),
            "provider": provider,
            "model_bindings": model_bindings,
            "roles": archon.resolve_roles(root, provider, model_bindings),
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


def observe_run(state_directory: Path, run: dict) -> Observation:
    owner_alive = (
        archon.owner_is_alive(run.get("owner") or {})
        if run["status"] == "running"
        else None
    )
    return observe(state_directory, run, time.time(), owner_alive)


def render_run(state_directory: Path, run: dict) -> str:
    observation = observe_run(state_directory, run)
    board = observation.board
    inbox = read_inbox(state_directory)
    unread = inbox[board["inbox_cursor"] :] if board else inbox
    summary = {
        "elapsed": (run.get("ended_at") or observation.now) - run["first_launched_at"],
        "error": run["error"],
        "cost": total_cost(observation.rows),
    }
    return render_card(
        CardInputs(
            board,
            shown_phase(state_directory, run),
            summary,
            unread,
            observation.record["roles"],
            running_activity_lines(observation),
        )
    )


def inspect(state_directory: Path, subject: str, events: int) -> str:
    run = current_run(state_directory)
    if not run:
        return NO_SESSION
    return inspection.inspect(observe_run(state_directory, run), subject, events)


def claim_finished_card(state_directory: Path) -> bool:
    marker = state_directory / FINISHED_CARD_MARKER
    if marker.exists():
        return False
    marker.touch()
    return True


def shows_finished_card(
    state_directory: Path, once_when_finished: bool, while_running: bool
) -> bool:
    if while_running:
        return False
    return not once_when_finished or claim_finished_card(state_directory)


def card(
    state_directory: Path, once_when_finished: bool = False, while_running: bool = False
) -> str:
    run = current_run(state_directory)
    if not run:
        return ""
    if run["status"] in TERMINAL_STATUSES and not shows_finished_card(
        state_directory, once_when_finished, while_running
    ):
        return ""
    return render_run(state_directory, run)

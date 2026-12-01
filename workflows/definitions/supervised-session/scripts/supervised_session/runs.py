import json
import time
from pathlib import Path

from archon_runs import TERMINAL_STATUSES
from supervised_session import archon
from supervised_session.board import load_record

FINISHED_CARD_MARKER = "finished-card-printed"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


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
        Path(record["root"]),
        record["goal"],
        state_directory,
        record["provider"],
        record["model_bindings"],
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
        "owner": observed["owner"],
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

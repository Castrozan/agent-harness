#!/usr/bin/env python3

from __future__ import annotations

import glob
import json
import os
import sys
import tempfile
import time
from datetime import datetime, timezone

from background_task_progress import describe_blockage, has_progressed, snapshot_task
from hook_state_directory import hook_state_directory
from interactive_session_detection import (
    is_clawde_background_agent_session,
    is_keyboard_driven_interactive_session,
)
from process_table import current_process_table

FIRST_QUIET_WINDOW_SECONDS = 180
LONGEST_QUIET_WINDOW_SECONDS = 2880
RESUMPTION_CHECK_SECONDS = 15
WAKE_EXIT_CODE = 2
TURN_ENTRY_TYPES = ("user", "assistant")
TRANSCRIPT_TAIL_BYTES = 262144


def running_shell_tasks(hook_input: dict) -> list[dict]:
    running = [
        task
        for task in hook_input.get("background_tasks") or []
        if task.get("status") == "running" and task.get("type") != "monitor"
    ]
    if any(task.get("type") != "shell" for task in running):
        return []
    return running


def session_resumed_since(transcript_path: str, stopped_at: datetime) -> bool:
    try:
        with open(transcript_path, "rb") as transcript:
            size = transcript.seek(0, os.SEEK_END)
            transcript.seek(max(size - TRANSCRIPT_TAIL_BYTES, 0))
            lines = transcript.read().splitlines()
    except OSError:
        return True
    for line in reversed(lines):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if entry.get("type") in TURN_ENTRY_TYPES and entry.get("timestamp"):
            written_at = datetime.fromisoformat(entry["timestamp"])
            return written_at > stopped_at
    return False


def task_output_paths(session_id: str, task_id: str) -> set[str]:
    roots = {"/tmp", "/private/tmp", tempfile.gettempdir()}
    return {
        os.path.realpath(path)
        for root in roots
        for path in glob.glob(
            f"{root}/claude-{os.getuid()}/*/{session_id}/tasks/{task_id}.output"
        )
    }


def snapshots_of(tasks: list[dict], session_id: str) -> dict:
    process_table = current_process_table()
    session_process_ids = process_table.ancestor_ids_of(os.getpid())
    return {
        task["id"]: snapshot_task(
            task,
            process_table,
            session_process_ids,
            task_output_paths(session_id, task["id"]),
        )
        for task in tasks
    }


class WakeLedger:
    def __init__(self, session_id: str):
        self.path = os.path.join(
            hook_state_directory(), f"background-wait-wakes-{session_id}.json"
        )

    def wakes_by_task(self) -> dict:
        try:
            with open(self.path) as ledger:
                return json.load(ledger)
        except (OSError, ValueError):
            return {}

    def quiet_window_for(self, tasks: list[dict]) -> int:
        wakes = self.wakes_by_task()
        fewest_wakes = min(wakes.get(task["id"], 0) for task in tasks)
        return min(
            FIRST_QUIET_WINDOW_SECONDS * 2**fewest_wakes, LONGEST_QUIET_WINDOW_SECONDS
        )

    def record_wake(self, tasks: list[dict]) -> None:
        wakes = self.wakes_by_task()
        with open(self.path, "w") as ledger:
            json.dump({task["id"]: wakes.get(task["id"], 0) + 1 for task in tasks}, ledger)


def stayed_idle_for(seconds: int, transcript_path: str, stopped_at: datetime) -> bool:
    harness_process_id = os.getppid()
    window_end = time.monotonic() + seconds
    while time.monotonic() < window_end:
        time.sleep(RESUMPTION_CHECK_SECONDS)
        if os.getppid() != harness_process_id:
            return False
        if session_resumed_since(transcript_path, stopped_at):
            return False
    return True


def stall_report(tasks: list[dict], snapshots: dict, quiet_seconds: int) -> str:
    lines = [
        f"Nothing you are waiting on has progressed for {quiet_seconds // 60} minutes: "
        "no output, no processor use, no change in what it waits for."
    ]
    lines += [
        f"- {task['id']} ({task.get('description', '')}): "
        f"{describe_blockage(snapshots[task['id']])}"
        for task in tasks
    ]
    lines.append(
        "Check whether each awaited thing can still happen. If not, stop the task and "
        "continue the work another way. If it is a healthy remote or peer job, do other "
        "work or end the turn again; the next check comes later."
    )
    return "\n".join(lines)


def watch(hook_input: dict) -> int:
    tasks = running_shell_tasks(hook_input)
    if not tasks:
        return 0
    stopped_at = datetime.now(timezone.utc)
    session_id = hook_input["session_id"]
    ledger = WakeLedger(session_id)
    quiet_seconds = ledger.quiet_window_for(tasks)
    earlier = snapshots_of(tasks, session_id)
    while stayed_idle_for(quiet_seconds, hook_input["transcript_path"], stopped_at):
        later = snapshots_of(tasks, session_id)
        if not any(
            has_progressed(earlier[task["id"]], later[task["id"]], quiet_seconds)
            for task in tasks
        ):
            ledger.record_wake(tasks)
            print(stall_report(tasks, later, quiet_seconds), file=sys.stderr)
            return WAKE_EXIT_CODE
        earlier = later
    return 0


def main() -> None:
    if not (
        is_keyboard_driven_interactive_session() or is_clawde_background_agent_session()
    ):
        sys.exit(0)
    sys.exit(watch(json.load(sys.stdin)))


if __name__ == "__main__":
    main()

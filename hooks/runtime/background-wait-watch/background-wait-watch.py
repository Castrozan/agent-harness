#!/usr/bin/env python3

from __future__ import annotations

import glob
import json
import os
import re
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
from process_table import current_process_table, wrote_an_open_file_since
from session_quiet import stayed_idle_for

STALL_NOTICE_GAPS_SECONDS = (60, 120, 300, 300, 600)
SLOW_NOTICE_AGES_SECONDS = (600, 1800)
LONGEST_SAMPLE_GAP_SECONDS = 120
SHARED_NOTICE_SECONDS = 60
WAKE_EXIT_CODE = 2
OUTSIDE_WAIT_COMMAND = re.compile(
    r"ci-watcher|gh run|glab|rebuild|nix build|wait-for-event|agent wait|a2a |"
    r"tail .*-[fF]|journalctl|until |sso login"
)
OUTSIDE_WAIT_DESCRIPTION = re.compile(
    r"\b(?:watch|wait|follow|poll|listen|monitor|until|rebuild|serve|run the .*server)",
    re.IGNORECASE,
)


def running_shell_tasks(hook_input: dict) -> list[dict]:
    return [
        task
        for task in hook_input.get("background_tasks") or []
        if task.get("status") == "running" and task.get("type") == "shell"
    ]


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


class WaitLedger:
    def __init__(self, session_id: str):
        self.path = os.path.join(
            hook_state_directory(), f"background-waits-{session_id}.json"
        )
        try:
            with open(self.path) as ledger:
                self.waits = json.load(ledger)
        except (OSError, ValueError):
            self.waits = {}

    def save(self, tasks: list[dict]) -> None:
        self.waits = {task["id"]: self.waits[task["id"]] for task in tasks}
        partial_path = f"{self.path}.{os.getpid()}"
        with open(partial_path, "w") as ledger:
            json.dump(self.waits, ledger)
        os.replace(partial_path, self.path)

    def observe(self, task_id: str, snapshot) -> None:
        now = time.monotonic()
        wait = self.waits.setdefault(
            task_id,
            {
                "first_seen": now,
                "quiet_since": now,
                "last_notice": now,
                "stall_notices": 0,
                "slow_notices": 0,
            },
        )
        if "sampled" in wait:
            earlier = snapshot._replace(
                processor_seconds_by_id={
                    int(process_id): seconds
                    for process_id, seconds in wait["processor_seconds"].items()
                },
                graphics_seconds=wait["graphics_seconds"],
                file_sizes=wait["file_sizes"],
            )
            if has_progressed(
                earlier, snapshot, now - wait["sampled"]
            ) or wrote_an_open_file_since(snapshot.process_ids, wait["sampled_at"]):
                wait["quiet_since"] = now
        wait.update(
            sampled=now,
            sampled_at=time.time(),
            processor_seconds=snapshot.processor_seconds_by_id,
            graphics_seconds=snapshot.graphics_seconds,
            file_sizes=snapshot.file_sizes,
        )


def seconds_until_stall_notice(wait: dict) -> float:
    gap = STALL_NOTICE_GAPS_SECONDS[
        min(wait["stall_notices"], len(STALL_NOTICE_GAPS_SECONDS) - 1)
    ]
    return max(wait["quiet_since"], wait["last_notice"]) + gap - time.monotonic()


def waits_on_something_outside(task: dict) -> bool:
    return bool(
        OUTSIDE_WAIT_COMMAND.search(task.get("command", ""))
        or OUTSIDE_WAIT_DESCRIPTION.search(task.get("description", ""))
    )


def seconds_until_slow_notice(task: dict, wait: dict) -> float:
    if wait["slow_notices"] >= len(
        SLOW_NOTICE_AGES_SECONDS
    ) or waits_on_something_outside(task):
        return float("inf")
    age = SLOW_NOTICE_AGES_SECONDS[wait["slow_notices"]]
    return wait["first_seen"] + age - time.monotonic()


def is_quiet(wait: dict) -> bool:
    return time.monotonic() - wait["quiet_since"] >= STALL_NOTICE_GAPS_SECONDS[0]


def minutes_since(moment: float) -> str:
    minutes = max(1, round((time.monotonic() - moment) / 60))
    return f"{minutes} minute{'s' if minutes > 1 else ''}"


def stall_report(stalled: list[dict], waits: dict, snapshots: dict) -> list[str]:
    lines = ["These background jobs look stuck: no output and almost no work done."]
    for task in stalled:
        wait = waits[task["id"]]
        lines.append(
            f"- {task['id']} ({task.get('description', '')}): stuck for "
            f"{minutes_since(wait['quiet_since'])}, notice {wait['stall_notices']}; "
            f"{describe_blockage(snapshots[task['id']])}"
        )
    lines.append(
        "Check each one again now, even if it was healthy at the last notice. A "
        "watcher outlives the job it watches, so look at that job itself, on the far "
        "machine when the watcher uses ssh. If it died, stop the task and continue "
        "another way. If you just confirmed it is alive, end the turn."
    )
    return lines


def slow_report(slow: list[dict], waits: dict) -> list[str]:
    return ["These background jobs still move, but they are slow."] + [
        f"- {task['id']} ({task.get('description', '')}): "
        f"{minutes_since(waits[task['id']]['first_seen'])} of waiting so far"
        for task in slow
    ]


def due_notice(tasks: list[dict], waits: dict, snapshots: dict) -> str | None:
    stalled = [
        task
        for task in tasks
        if is_quiet(waits[task["id"]])
        and seconds_until_stall_notice(waits[task["id"]]) <= SHARED_NOTICE_SECONDS
    ]
    if all(seconds_until_stall_notice(waits[task["id"]]) > 0 for task in stalled):
        stalled = []
    slow = [
        task
        for task in tasks
        if not is_quiet(waits[task["id"]])
        and seconds_until_slow_notice(task, waits[task["id"]]) <= 0
    ]
    if not stalled and not slow:
        return None
    for task in stalled:
        waits[task["id"]]["stall_notices"] += 1
        waits[task["id"]]["last_notice"] = time.monotonic()
    for task in slow:
        waits[task["id"]]["slow_notices"] += 1
    lines = stall_report(stalled, waits, snapshots) if stalled else []
    lines += slow_report(slow, waits) if slow else []
    lines.append(
        "You are taking too long. Optimize this if you can: drop work whose answer is "
        "already clear, split it, or use a faster tool or machine. If this is already "
        "the fastest way, let it run."
    )
    return "\n".join(lines)


def seconds_until_next_sample(tasks: list[dict], waits: dict) -> float:
    deadlines = [LONGEST_SAMPLE_GAP_SECONDS]
    for task in tasks:
        wait = waits[task["id"]]
        deadlines.append(seconds_until_stall_notice(wait))
        if not is_quiet(wait):
            deadlines.append(seconds_until_slow_notice(task, wait))
    return max(1, min(deadlines))


def watch(hook_input: dict) -> int:
    tasks = running_shell_tasks(hook_input)
    if not tasks:
        return 0
    stopped_at = datetime.now(timezone.utc)
    session_id = hook_input["session_id"]
    ledger = WaitLedger(session_id)
    while True:
        snapshots = snapshots_of(tasks, session_id)
        for task in tasks:
            ledger.observe(task["id"], snapshots[task["id"]])
        notice = due_notice(tasks, ledger.waits, snapshots)
        ledger.save(tasks)
        if notice:
            print(notice, file=sys.stderr)
            return WAKE_EXIT_CODE
        if not stayed_idle_for(
            seconds_until_next_sample(tasks, ledger.waits),
            hook_input["transcript_path"],
            stopped_at,
        ):
            return 0


def main() -> None:
    if not (
        is_keyboard_driven_interactive_session() or is_clawde_background_agent_session()
    ):
        sys.exit(0)
    sys.exit(watch(json.load(sys.stdin)))


if __name__ == "__main__":
    main()

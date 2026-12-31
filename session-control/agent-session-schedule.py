#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import subprocess
import sys
import time
from datetime import datetime

from agent_session import (
    move_arrival,
    rex_block,
    rex_pane,
    schedule_job,
    schedule_store,
)
from agent_session.move_find import identifier_in
from agent_session.move_place import MoveFailed, this_place
from agent_session.rex_resume_command import resume_command_opening_with
from agent_session.schedule_trigger import (
    ScheduleRefused,
    cron_fields,
    described,
    moment_from,
)

REX_DEADLINE_SECONDS = 600
REX_RETRY_SECONDS = 15
OUTPUT_CHARACTERS = 3000
INBOX_POLL_SECONDS = 5
DELIVERY_ATTEMPTS = 5


def _trigger_from(options: argparse.Namespace) -> dict:
    if options.at:
        moment = moment_from(options.at, datetime.now())
        return {"kind": "at", "value": moment.isoformat()}
    if options.cron:
        cron_fields(options.cron)
        return {"kind": "cron", "value": options.cron}
    return {"kind": "when", "value": options.when}


def _labels_around(block: str) -> tuple[str, str]:
    view = rex_block.session_view(block)
    for window in view.get("windows", []):
        if block in rex_block.blocks_in(window):
            return view.get("label") or "", window.get("label") or ""
    return view.get("label") or "", ""


def create(arguments: list[str]) -> None:
    parser = argparse.ArgumentParser(prog="agent-session schedule")
    trigger_options = parser.add_mutually_exclusive_group(required=True)
    trigger_options.add_argument("--at", metavar="TIME")
    trigger_options.add_argument("--cron", metavar="EXPRESSION")
    trigger_options.add_argument("--when", metavar="COMMAND")
    parser.add_argument("prompt")
    options = parser.parse_args(arguments)
    if not options.prompt.strip():
        raise ScheduleRefused("the prompt is empty")
    trigger = _trigger_from(options)
    block = os.environ.get("REX_BLOCK", "")
    if not block:
        raise ScheduleRefused("No enclosing Rex pane was found.")
    record = rex_pane.enclosing_resume_record(block)
    if resume_command_opening_with(record, options.prompt) is None:
        raise ScheduleRefused(f"{record['program']} cannot be reopened with a prompt")
    session_label, window_label = _labels_around(block)
    slug = re.sub(r"[^a-z0-9]+", "-", window_label.lower()).strip("-")[:40]
    name = f"{slug or record['program']}-{secrets.token_hex(2)}"
    schedule_store.save(
        {
            "name": name,
            "trigger": trigger,
            "prompt": options.prompt,
            "created": datetime.now().isoformat(timespec="minutes"),
            "identifier": identifier_in(
                record["program"], [str(word) for word in record["command"]]
            ),
            "record": record,
            "session_label": session_label,
            "window_label": window_label or name,
            "failure": "",
        }
    )
    try:
        schedule_job.install(name, trigger, schedule_store.log_path(name))
    except (ScheduleRefused, OSError):
        schedule_job.uninstall(name, from_inside_the_job=False)
        schedule_store.forget(name)
        raise
    print(
        f"Scheduled {name}: this session comes back {described(trigger)}.\n"
        "If nothing else is left to do here, run `agent-session exit` last: it comes "
        "back even when closed."
    )


def show_all() -> None:
    schedules = schedule_store.every_schedule()
    if not schedules:
        print("No session is scheduled on this machine.")
    for schedule in schedules:
        print(f"{schedule['name']}  {described(schedule['trigger'])}")
        print(f"  {schedule['prompt'].splitlines()[0][:100]}")
        if schedule["failure"]:
            print(f"  FAILED {schedule['failure']}")


def cancel(name: str) -> None:
    schedule_store.load(name)
    schedule_job.uninstall(name, from_inside_the_job=False)
    schedule_store.forget(name)
    print(f"Cancelled {name}.")


def _wait_for_trigger(schedule: dict) -> str:
    completed = subprocess.run(
        ["bash", "-c", schedule["trigger"]["value"]],
        cwd=schedule["record"]["cwd"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
        check=False,
    )
    output = completed.stdout.strip()[-OUTPUT_CHARACTERS:]
    return f"It exited with status {completed.returncode} and printed:\n{output}"


def _opening_prompt(schedule: dict, outcome: str, was_open: bool) -> str:
    trigger = schedule["trigger"]
    lines = [
        f"This is the schedule {schedule['name']} you set on {schedule['created']}, "
        f"{described(trigger)}. It is now {datetime.now():%Y-%m-%d %H:%M}."
    ]
    if outcome:
        lines.append(outcome)
    lines += ["", schedule["prompt"], ""]
    if trigger["kind"] == "cron":
        lines.append(
            "It will fire again; once it is no longer needed, run "
            f"`agent-session schedule cancel {schedule['name']}`."
        )
    if not was_open:
        lines.append(
            "Do only this work, then leave a short result and run `agent-session exit` "
            "last, so no session stays open. While a background job of yours still "
            "runs, end your turn and exit after it. Stay open only for a decision that "
            "Lucas alone can make, and ask it."
        )
    return "\n".join(lines).strip()


def _open_block_of(identifier: str) -> str | None:
    for session in rex_block.session_identifiers():
        for window in rex_block.session_view(session).get("windows", []):
            for block in rex_block.blocks_in(window):
                for record in rex_block.program_resume_records(block):
                    command = [str(word) for word in record.get("command") or []]
                    owner = record.get("owner") or {}
                    process = owner.get("pid")
                    if (
                        identifier in command
                        and process
                        and rex_pane.process_is_running(process)
                    ):
                        return block
    return None


def _where_to_deliver(schedule: dict) -> tuple[str | None, str]:
    deadline = time.monotonic() + REX_DEADLINE_SECONDS
    while True:
        try:
            block = _open_block_of(schedule["identifier"])
            if block:
                return block, ""
            return None, move_arrival.rex_session_on(
                this_place(), schedule["session_label"]
            )
        except (rex_block.RexCommandFailed, MoveFailed):
            if time.monotonic() >= deadline:
                raise
            time.sleep(REX_RETRY_SECONDS)


def _reopen(schedule: dict, rex_session: str, prompt: str) -> None:
    record = schedule["record"]
    place = this_place()
    tab = move_arrival.open_tab(
        place,
        rex_session,
        schedule["window_label"],
        record["cwd"],
        resume_command_opening_with(record, prompt),
        record.get("env") or [],
    )
    try:
        move_arrival.wait_until_it_works(place, tab)
    except MoveFailed as failure:
        raise move_arrival.withdraw(place, tab, failure) from failure


def _a2a(*arguments: str) -> dict:
    completed = subprocess.run(
        ["a2a", *arguments], capture_output=True, text=True, check=False
    )
    if completed.returncode != 0:
        raise ScheduleRefused(
            f"the open session cannot be messaged: {completed.stderr.strip()}"
        )
    return json.loads(completed.stdout)


def _taken_by_open_session(block: str, prompt: str) -> bool:
    message = _a2a("notify", block, prompt, "--sender", "agent-session")["id"]
    while True:
        try:
            waiting = _a2a("inbox", block)["messages"]
        except ScheduleRefused:
            return False
        if not any(
            entry["id"] == message and entry["deliveryState"] == "pending"
            for entry in waiting
        ):
            return True
        time.sleep(INBOX_POLL_SECONDS)


def _deliver(schedule: dict, outcome: str) -> None:
    for _ in range(DELIVERY_ATTEMPTS):
        with schedule_store.one_delivery_at_a_time(schedule["identifier"]):
            open_block, rex_session = _where_to_deliver(schedule)
            if open_block is None:
                prompt = _opening_prompt(schedule, outcome, was_open=False)
                _reopen(schedule, rex_session, prompt)
                return
        prompt = _opening_prompt(schedule, outcome, was_open=True)
        if _taken_by_open_session(open_block, prompt):
            return
    raise ScheduleRefused("the session is open but never took the message")


def fire(name: str, waits_for_trigger: bool) -> None:
    schedule = schedule_store.load(name)
    trigger = schedule["trigger"]
    outcome = ""
    if waits_for_trigger and trigger["kind"] == "at":
        if datetime.now() < datetime.fromisoformat(trigger["value"]):
            return
    try:
        if waits_for_trigger and trigger["kind"] == "when":
            outcome = _wait_for_trigger(schedule)
        _deliver(schedule, outcome)
    except Exception as failure:
        schedule["failure"] = f"{datetime.now():%Y-%m-%d %H:%M}: {failure}"
        schedule_store.save(schedule)
        raise
    if trigger["kind"] == "cron":
        schedule["failure"] = ""
        schedule_store.save(schedule)
        return
    schedule_store.forget(name)
    schedule_job.uninstall(name, from_inside_the_job=waits_for_trigger)


def main() -> int:
    arguments = sys.argv[1:]
    try:
        match arguments:
            case ["list"]:
                show_all()
            case ["cancel", name]:
                cancel(name)
            case ["run", name]:
                fire(name, waits_for_trigger=False)
            case ["job", name]:
                fire(name, waits_for_trigger=True)
            case _:
                create(arguments)
    except (
        ScheduleRefused,
        MoveFailed,
        rex_pane.PaneOperationRefused,
        rex_block.RexCommandFailed,
        OSError,
        subprocess.SubprocessError,
    ) as failure:
        print(f"agent-session schedule: {failure}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

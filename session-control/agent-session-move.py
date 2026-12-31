#!/usr/bin/env python3

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

from agent_session import move_arrival, rex_block, rex_pane
from agent_session.move_conversation import (
    carry_conversation,
    command_after_move,
    refuse_a_different_copy,
    retire,
)
from agent_session.move_destination import (
    DirectoryState,
    how_the_project_travels,
    inspect_directory,
    joined,
    matching_root,
    path_under,
)
from agent_session.move_find import find_conversation, identifier_in
from agent_session.move_place import (
    MoveFailed,
    Place,
    known_hosts,
    place_on,
    this_machine_name,
    this_place,
)
from agent_session.move_project import carry_project, ignored_work_directory
from agent_session.rex_resume_command import resume_command_opening_with

USAGE = "usage: agent-session move HOST | HOST:DIR | DIR [--leave-large]"
RUN_AFTER_EXIT_PROGRAM = "agent-session-rex-pane"
PLANS = Path.home() / ".local/state/agent-session/moves"
LARGE_MEBIBYTES = 200


def _say(text: str) -> None:
    print(text, flush=True)


def _place_and_directory(target: str) -> tuple[Place, str | None]:
    name, colon, directory = target.partition(":")
    if name == this_machine_name() and directory:
        return this_place(), os.path.abspath(os.path.expanduser(directory))
    if "/" not in name and not name.startswith((".", "~")):
        hosts = known_hosts()
        if name in hosts:
            place = place_on(hosts[name])
            if not directory:
                return place, None
            directory = place.expand(directory)
            if not directory.startswith("/"):
                directory = f"{place.home}/{directory}"
            return place, directory.rstrip("/") or "/"
        if colon or not os.path.isdir(target):
            raise MoveFailed(
                f"{target} is neither a directory nor one of Rex's hosts: "
                f"{', '.join(sorted(hosts))}. Write a new directory as ./{target}"
            )
    return this_place(), os.path.abspath(os.path.expanduser(target))


def _mebibytes(path: Path) -> int:
    listed = subprocess.run(
        ["du", "-sk", str(path)], capture_output=True, text=True, check=False
    ).stdout.split()
    return int(listed[0]) // 1024 if listed else 0


def _refuse_large(paths: list[Path], place: Place, may_stay: bool) -> None:
    sizes = {path: _mebibytes(path) for path in paths}
    if sum(sizes.values()) <= LARGE_MEBIBYTES:
        return
    listed = ", ".join(f"{path} ({size} MiB)" for path, size in sizes.items())
    advice = (
        "Delete what can be made again, or pass --leave-large to leave them here."
        if may_stay
        else f"Copy it to {place.host} yourself, then move there."
    )
    raise MoveFailed(
        f"over {LARGE_MEBIBYTES} MiB would travel while no session runs: {listed}. "
        f"{advice}"
    )


def _window_labels(block_identifier: str) -> tuple[str, str]:
    view = rex_block.session_view(block_identifier)
    for window in view.get("windows", []):
        if window.get("focused_block_id") == block_identifier:
            return view.get("label") or "", window.get("label") or ""
    return view.get("label") or "", ""


def start(target: str, leave_large: bool) -> None:
    block = os.environ.get("REX_BLOCK", "")
    run_after_exit = shutil.which(RUN_AFTER_EXIT_PROGRAM)
    if not block or run_after_exit is None:
        raise MoveFailed("No enclosing Rex pane was found.")
    record = rex_pane.enclosing_resume_record(block)
    program = record["program"]
    here = this_place()
    origin = record["cwd"]
    command = [str(word) for word in record["command"]]
    conversation = find_conversation(
        program, identifier_in(program, command), origin, here
    )
    _say(
        f"Checking {target}. A slow link makes this take minutes; when the checks pass "
        "this session ends here and resumes there, so end your turn and leave this be."
    )
    place, requested = _place_and_directory(target)
    source = inspect_directory(here, origin)
    source_root = source.root or origin
    inside = path_under(source_root, origin)
    root = requested or matching_root(source, source_root, here.home, place)
    state = inspect_directory(place, root)
    way = how_the_project_travels(source, origin, here.home, state)
    is_new = way in ("clone", "copy")
    directory = root if requested and not is_new else joined(root, inside)
    if place.host is None:
        directory = os.path.realpath(directory)
        if directory == os.path.realpath(origin):
            raise MoveFailed(f"this session already runs in {origin}")
        if is_new and Path(directory).is_relative_to(os.path.realpath(source_root)):
            raise MoveFailed(f"{directory} is inside {source_root}, which would travel")
    elif not place.run('command -v "$1" || true', program).strip():
        raise MoveFailed(f"{program} is not installed on {place.host}")
    refuse_a_different_copy(conversation, here, place, directory)
    session_label, window_label = _window_labels(block)
    rex_session = ""
    if place.host is not None:
        rex_session = move_arrival.rex_session_on(place.host, session_label)
        if way == "copy":
            _refuse_large([Path(origin)], place, False)
        if not leave_large:
            ignored_work = ignored_work_directory(source) if way != "stay" else None
            extra = [ignored_work] if ignored_work else []
            _refuse_large([*conversation.temporary, *extra], place, True)
    plan = {
        "record": record,
        "identifier": conversation.identifier,
        "origin": origin,
        "source": vars(source),
        "place": vars(place),
        "root": state.root or root,
        "directory": directory,
        "way": way,
        "leave_large": leave_large,
        "rex_session": rex_session,
        "label": window_label or Path(directory).name,
    }
    PLANS.mkdir(parents=True, exist_ok=True)
    plan_path = PLANS / f"{conversation.identifier}.json"
    plan_path.write_text(json.dumps(plan, indent=2))
    finish_command = [
        sys.executable,
        "-E",
        "-s",
        "-B",
        os.path.abspath(__file__),
        "--finish",
        str(plan_path),
    ]
    rex_pane.replace_agent(
        block, record, finish_command, [run_after_exit, "run-after-exit"]
    )


def _arrival_prompt(plan: dict, here: Place, place: Place, notes: list[str]) -> str:
    origin, directory = plan["origin"], plan["directory"]
    machine = this_machine_name()
    lines = [
        f"Lucas asked this session to move, and it has: you now run in {directory}"
        + (f" on {place.host}" if place.host else "")
        + f", no longer in {origin}"
        + (f" on {machine}." if place.host else ".")
    ]
    if place.host:
        lines.append(
            f"Paths from before are {machine}'s: {here.home} there is {place.home} "
            f"here, and {here.temporary_directory()} is {place.temporary_directory()}. "
            f"What did not travel is still on {machine}, over `ssh {machine}`."
        )
    lines += notes
    lines.append(
        "Background jobs, watchers and tunnels started before the move ended with the "
        f"old process{f' or still run on {machine}' if place.host else ''}: start again "
        "what you still need. Tell Lucas in one line where you run now, then continue "
        "where you left off."
    )
    return "\n".join(lines)


def _carry(plan: dict) -> list[str] | None:
    here, place = this_place(), Place(**plan["place"])
    record, directory = plan["record"], plan["directory"]
    source = DirectoryState(**plan["source"])
    command = [str(word) for word in record["command"]]
    conversation = find_conversation(
        record["program"],
        identifier_in(record["program"], command),
        plan["origin"],
        here,
    )
    _say(f"Moving this session to {place.host or 'this machine'}:{directory}")
    _say("Carrying the project")
    notes = carry_project(
        plan["way"],
        source,
        plan["origin"],
        place,
        plan["root"],
        plan["identifier"],
        not plan["leave_large"],
    )
    _say("Carrying the conversation")
    notes += carry_conversation(
        conversation, here, place, directory, not plan["leave_large"]
    )
    if plan["leave_large"] and place.host:
        left = [*conversation.temporary, ignored_work_directory(source)]
        notes.append(f"Left behind: {', '.join(str(path) for path in left if path)}.")
    moved_command = resume_command_opening_with(
        {
            **record,
            "command": command_after_move(
                command, conversation, here, place, directory
            ),
        },
        _arrival_prompt(plan, here, place, notes),
    )
    if place.host is None:
        os.chdir(directory)
        retire(conversation, here, place, directory)
        return moved_command
    _say(f"Opening it on {place.host}")
    tab = move_arrival.open_tab(
        place.host, plan["rex_session"], plan["label"], directory, moved_command
    )
    try:
        move_arrival.wait_until_it_works(place.host, tab)
    except MoveFailed as failure:
        raise move_arrival.withdraw(place.host, tab, failure) from failure
    retire(conversation, here, place, directory)
    return None


def finish(plan_path: Path) -> int:
    plan = json.loads(plan_path.read_text())
    try:
        command = _carry(plan)
    except Exception as failure:
        if not isinstance(failure, MoveFailed):
            traceback.print_exc()
        os.chdir(plan["origin"])
        command = resume_command_opening_with(
            plan["record"],
            f"The move to {plan['place']['host'] or 'this machine'}:"
            f"{plan['directory']} failed, and you still run in {plan['origin']} on "
            f"{this_machine_name()}: {failure}\nThe project there may be half copied. "
            "Tell Lucas, and fix the cause before moving again.",
        )
    if command is None:
        return 0
    os.execvp(command[0], command)


def main() -> int:
    arguments = sys.argv[1:]
    if len(arguments) == 2 and arguments[0] == "--finish":
        return finish(Path(arguments[1]))
    leave_large = "--leave-large" in arguments
    targets = [word for word in arguments if word != "--leave-large"]
    if len(targets) != 1 or targets[0].startswith("-"):
        print(USAGE, file=sys.stderr)
        return 2
    try:
        start(targets[0], leave_large)
    except (
        MoveFailed,
        rex_pane.PaneOperationRefused,
        rex_block.RexCommandFailed,
        OSError,
        subprocess.SubprocessError,
    ) as failure:
        print(f"Not moved: {failure}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

import os
import re
import shlex
from collections import namedtuple

CLIPPED_SUFFIX = re.compile(r"… \[\+\d+ chars\]$")
NEWLINE = re.compile(r"\n|\\012")
ESCAPED_CHARACTER = re.compile(r"\\\d{3}")
INSIGNIFICANT_CHARACTERS = re.compile(r"[^A-Za-z0-9]+")
IDLE_PROCESSOR_SHARE = 0.02
IDLE_GRAPHICS_SHARE = 0.001
DURATION_PROGRAMS = {"sleep", "gsleep", "timeout", "gtimeout"}
PROCESS_ID_OPTIONS = {"-p", "--pid", "-w", "-0"}
MAXIMUM_REPORTED_COMMAND_LENGTH = 160
MAXIMUM_REPORTED_LEAVES = 3
SHELL_SNAPSHOT_MARK = "shell-snapshots"
LONGEST_START_DIFFERENCE_SECONDS = 2

TaskSnapshot = namedtuple(
    "TaskSnapshot",
    "processor_seconds_by_id graphics_seconds file_sizes process_ids leaves awaited",
)


def _significant_lines(command: str) -> list[str]:
    lines = [
        INSIGNIFICANT_CHARACTERS.sub("", ESCAPED_CHARACTER.sub("", line))
        for line in NEWLINE.split(CLIPPED_SUFFIX.sub("", command))
    ]
    return [line for line in lines if line]


def _runs_command(process_command: str, task_command: str) -> bool:
    process_text = "".join(_significant_lines(process_command))
    task_lines = _significant_lines(task_command)
    return bool(task_lines) and all(line in process_text for line in task_lines)


def _words_of(command: str) -> list[str]:
    try:
        return shlex.split(command)
    except ValueError:
        return command.split()


def _process_id_candidates(words: list[str]) -> set[int]:
    if not words or os.path.basename(words[0]) in DURATION_PROGRAMS:
        return set()
    return {
        int(word)
        for option, word in zip(words, words[1:])
        if word.isdigit()
        and (not option.startswith("-") or option in PROCESS_ID_OPTIONS)
    }


def _awaited_process_ids(leaves, process_table, own_process_ids) -> set[int]:
    return {
        process_id
        for leaf in leaves
        for process_id in _process_id_candidates(_words_of(leaf.command))
        if process_id in process_table.process_by_id
        and process_id > 1
        and process_id not in own_process_ids
    }


def _file_size(path: str) -> int:
    try:
        return os.stat(path).st_size
    except OSError:
        return -1


def _awaited_files(processes) -> set[str]:
    return {
        word
        for process in processes
        for word in _words_of(process.command)[1:]
        if word.startswith("/") and os.path.isfile(word)
    }


def _output_created_at(output_paths) -> float | None:
    for path in output_paths:
        try:
            return os.stat(path).st_birthtime
        except (OSError, AttributeError):
            continue
    return None


def _roots_started_with_output(process_table, session_process_ids, output_paths):
    created_at = _output_created_at(output_paths)
    if created_at is None:
        return []
    candidates = [
        process
        for process in process_table.process_by_id.values()
        if process.parent_id in session_process_ids
        and process.process_id not in session_process_ids
        and process.group_id == process.process_id
        and SHELL_SNAPSHOT_MARK not in process.command
        and abs(process.started_at - created_at) <= LONGEST_START_DIFFERENCE_SECONDS
    ]
    return sorted(candidates, key=lambda root: abs(root.started_at - created_at))[:1]


def snapshot_task(
    task: dict, process_table, session_process_ids, output_paths
) -> TaskSnapshot:
    roots = [
        process
        for process in process_table.process_by_id.values()
        if process.parent_id in session_process_ids
        and process.process_id not in session_process_ids
        and _runs_command(process.command, task.get("command", ""))
    ] or _roots_started_with_output(process_table, session_process_ids, output_paths)
    tree = [
        member
        for root in roots
        for member in process_table.tree_under(root.process_id)
    ]
    leaves = process_table.leaves_of(tree)
    own_process_ids = {process.process_id for process in tree}
    awaited = [
        process
        for process_id in _awaited_process_ids(leaves, process_table, own_process_ids)
        for process in process_table.tree_under(process_id)
    ]
    return TaskSnapshot(
        {
            process.process_id: process.processor_seconds
            for process in tree + awaited
        },
        sum(process.graphics_seconds for process in tree + awaited),
        {path: _file_size(path) for path in _awaited_files(leaves + awaited) | output_paths},
        own_process_ids | {process.process_id for process in awaited},
        leaves,
        awaited,
    )


def has_progressed(
    earlier: TaskSnapshot, later: TaskSnapshot, elapsed_seconds: float
) -> bool:
    processor_seconds = sum(
        seconds - earlier.processor_seconds_by_id.get(process_id, 0)
        for process_id, seconds in later.processor_seconds_by_id.items()
    )
    if processor_seconds > elapsed_seconds * IDLE_PROCESSOR_SHARE:
        return True
    graphics_seconds = later.graphics_seconds - earlier.graphics_seconds
    if graphics_seconds > elapsed_seconds * IDLE_GRAPHICS_SHARE:
        return True
    return any(
        size != earlier.file_sizes.get(path, size)
        for path, size in later.file_sizes.items()
    )


def _clipped(command: str) -> str:
    return " ".join(NEWLINE.sub(" ", command).split())[:MAXIMUM_REPORTED_COMMAND_LENGTH]


def describe_blockage(snapshot: TaskSnapshot) -> str:
    if not snapshot.process_ids:
        return "its processes cannot be seen from here, which does not prove it died"
    leaves = "; ".join(
        f"pid {leaf.process_id} `{_clipped(leaf.command)}`"
        for leaf in snapshot.leaves[:MAXIMUM_REPORTED_LEAVES]
    )
    awaited = "; ".join(
        f"pid {process.process_id} `{_clipped(process.command)}`"
        for process in snapshot.awaited[:MAXIMUM_REPORTED_LEAVES]
    )
    return f"blocked in {leaves}" + (f", waiting on idle {awaited}" if awaited else "")

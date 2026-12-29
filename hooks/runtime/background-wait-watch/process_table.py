from __future__ import annotations

import os
import re
import subprocess
import sys
import time
from collections import defaultdict, namedtuple

PROCESS_LIST_COMMAND = ["ps", "-Awwo", "pid=,ppid=,pgid=,etime=,time=,command="]
PROCESS_LINE = re.compile(
    r"\s*(\d+)\s+(\d+)\s+(\d+)\s+([\d:.-]+)\s+([\d:.-]+)\s+(.*)"
)
GRAPHICS_CLIENT_COMMAND = ["ioreg", "-r", "-c", "AGXDeviceUserClient", "-l", "-w0"]
GRAPHICS_CLIENT_OWNER = re.compile(r'"IOUserClientCreator" = "pid (\d+),')
GRAPHICS_NANOSECONDS = re.compile(r'"accumulatedGPUTime"=(\d+)')
OPEN_FILES_TIMEOUT_SECONDS = 10
SECONDS_PER_DAY = 86400
READABLE_TEXT_LOCALE = {"LC_ALL": "en_US.UTF-8"}

Process = namedtuple(
    "Process",
    "process_id parent_id group_id started_at processor_seconds graphics_seconds "
    "command",
)


def processor_seconds_in(clock_text: str) -> float:
    days, _, clock = clock_text.rpartition("-")
    seconds = 0.0
    for part in clock.split(":"):
        seconds = seconds * 60 + float(part)
    return seconds + int(days or 0) * SECONDS_PER_DAY


class ProcessTable:
    def __init__(self, processes):
        self.process_by_id = {process.process_id: process for process in processes}
        self.children_by_parent_id = defaultdict(list)
        for process in processes:
            self.children_by_parent_id[process.parent_id].append(process)

    def tree_under(self, process_id: int) -> list[Process]:
        root = self.process_by_id.get(process_id)
        tree = [root] if root else []
        for process in tree:
            tree.extend(self.children_by_parent_id[process.process_id])
        return tree

    def leaves_of(self, tree: list[Process]) -> list[Process]:
        return [
            process
            for process in tree
            if not self.children_by_parent_id[process.process_id]
        ]

    def ancestor_ids_of(self, process_id: int) -> set[int]:
        ancestor_ids = set()
        process = self.process_by_id.get(process_id)
        while process and process.parent_id > 1:
            ancestor_ids.add(process.parent_id)
            process = self.process_by_id.get(process.parent_id)
        return ancestor_ids


def _output_of(command: list[str]) -> str:
    try:
        return subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            encoding="utf-8",
            errors="replace",
            timeout=OPEN_FILES_TIMEOUT_SECONDS,
        ).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _graphics_seconds_by_process_id() -> dict[int, float]:
    seconds_by_process_id = defaultdict(float)
    if sys.platform != "darwin":
        return seconds_by_process_id
    for client in _output_of(GRAPHICS_CLIENT_COMMAND).split("+-o "):
        owner = GRAPHICS_CLIENT_OWNER.search(client)
        if owner:
            seconds_by_process_id[int(owner[1])] += (
                sum(map(int, GRAPHICS_NANOSECONDS.findall(client))) / 1e9
            )
    return seconds_by_process_id


def _open_paths(process_ids) -> set[str]:
    if sys.platform == "darwin":
        listing = _output_of(
            ["lsof", "-nPw", "-Fn", "-p", ",".join(map(str, sorted(process_ids)))]
        )
        return {line[1:] for line in listing.splitlines() if line.startswith("n/")}
    paths = set()
    for process_id in process_ids:
        directory = f"/proc/{process_id}/fd"
        try:
            for descriptor in os.listdir(directory):
                paths.add(os.readlink(os.path.join(directory, descriptor)))
        except OSError:
            continue
    return paths


def wrote_an_open_file_since(process_ids, moment: float) -> bool:
    if not process_ids:
        return False
    for path in _open_paths(process_ids):
        try:
            if os.path.isfile(path) and os.stat(path).st_mtime > moment:
                return True
        except OSError:
            continue
    return False


def current_process_table() -> ProcessTable:
    listing = subprocess.run(
        PROCESS_LIST_COMMAND,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        env=os.environ | READABLE_TEXT_LOCALE,
        check=True,
    ).stdout
    now = time.time()
    graphics_seconds = _graphics_seconds_by_process_id()
    processes = []
    for line in listing.splitlines():
        match = PROCESS_LINE.match(line)
        if match:
            process_id, parent_id, group_id, age_text, clock_text, command = (
                match.groups()
            )
            processes.append(
                Process(
                    int(process_id),
                    int(parent_id),
                    int(group_id),
                    now - processor_seconds_in(age_text),
                    processor_seconds_in(clock_text),
                    graphics_seconds.get(int(process_id), 0.0),
                    command,
                )
            )
    return ProcessTable(processes)

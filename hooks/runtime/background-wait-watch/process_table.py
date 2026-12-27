from __future__ import annotations

import os
import re
import subprocess
from collections import defaultdict, namedtuple

PROCESS_LIST_COMMAND = ["ps", "-Awwo", "pid=,ppid=,time=,command="]
PROCESS_LINE = re.compile(r"\s*(\d+)\s+(\d+)\s+([\d:.-]+)\s+(.*)")
SECONDS_PER_DAY = 86400
READABLE_TEXT_LOCALE = {"LC_ALL": "en_US.UTF-8"}

Process = namedtuple("Process", "process_id parent_id processor_seconds command")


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


def current_process_table() -> ProcessTable:
    listing = subprocess.run(
        PROCESS_LIST_COMMAND,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        env=os.environ | READABLE_TEXT_LOCALE,
        check=True,
    ).stdout
    processes = []
    for line in listing.splitlines():
        match = PROCESS_LINE.match(line)
        if match:
            process_id, parent_id, clock_text, command = match.groups()
            processes.append(
                Process(
                    int(process_id),
                    int(parent_id),
                    processor_seconds_in(clock_text),
                    command,
                )
            )
    return ProcessTable(processes)

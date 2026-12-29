from __future__ import annotations

import subprocess

PROCESS_LISTING_TIMEOUT_SECONDS = 10


def process_info_for(process_identifier: int) -> tuple[int, str] | None:
    parent_process = subprocess.run(
        ["ps", "-p", str(process_identifier), "-o", "ppid="],
        capture_output=True,
        text=True,
        check=False,
    )
    command_process = subprocess.run(
        ["ps", "-ww", "-p", str(process_identifier), "-o", "command="],
        capture_output=True,
        text=True,
        check=False,
    )
    if parent_process.returncode != 0 or command_process.returncode != 0:
        return None
    try:
        parent_process_identifier = int(parent_process.stdout.strip())
    except ValueError:
        return None
    return parent_process_identifier, command_process.stdout.strip()


def _parent_process_identifiers() -> dict[int, int]:
    process_listing = subprocess.run(
        ["ps", "-A", "-o", "pid=,ppid="],
        capture_output=True,
        text=True,
        check=False,
        timeout=PROCESS_LISTING_TIMEOUT_SECONDS,
    )
    parent_process_identifiers = {}
    for line in process_listing.stdout.splitlines():
        fields = line.split()
        if len(fields) == 2 and fields[0].isdigit() and fields[1].isdigit():
            parent_process_identifiers[int(fields[0])] = int(fields[1])
    return parent_process_identifiers


def process_lineage(process_identifier: int) -> set[int]:
    parent_process_identifiers = _parent_process_identifiers()
    lineage = set()
    current_process_identifier = process_identifier
    while current_process_identifier > 1 and current_process_identifier not in lineage:
        lineage.add(current_process_identifier)
        current_process_identifier = parent_process_identifiers.get(
            current_process_identifier, 0
        )
    return lineage

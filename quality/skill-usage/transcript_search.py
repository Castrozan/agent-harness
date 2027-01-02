from __future__ import annotations

import json
import subprocess
from collections.abc import Iterator
from datetime import datetime
from itertools import batched
from pathlib import Path

TRANSCRIPTS_PER_SEARCH = 1000
SEARCH_THREADS = 4


def recent_transcripts(directory: Path, since: datetime) -> list[Path]:
    return sorted(
        path
        for path in directory.rglob("*.jsonl")
        if path.is_file() and path.stat().st_mtime >= since.timestamp()
    )


def parsed_record(line: bytes) -> dict | None:
    try:
        record = json.loads(line)
    except ValueError:
        return None
    return record if isinstance(record, dict) else None


def matching_records(
    directory: Path, since: datetime, patterns: tuple[str, ...]
) -> Iterator[tuple[str, dict]]:
    for transcripts in batched(
        recent_transcripts(directory, since), TRANSCRIPTS_PER_SEARCH
    ):
        yield from records_matching(transcripts, patterns)


def records_matching(
    transcripts: tuple[Path, ...], patterns: tuple[str, ...]
) -> Iterator[tuple[str, dict]]:
    command = [
        "rg",
        "--no-config",
        "--text",
        "--null",
        "--with-filename",
        "--no-heading",
        "--no-line-number",
        "--color=never",
        f"--threads={SEARCH_THREADS}",
        *(f"--regexp={pattern}" for pattern in patterns),
        "--",
        *map(str, transcripts),
    ]
    with subprocess.Popen(command, stdout=subprocess.PIPE) as search:
        for output_line in search.stdout:
            transcript, _, line = output_line.partition(b"\0")
            record = parsed_record(line)
            if record:
                yield transcript.decode(errors="replace"), record
    if search.returncode not in (0, 1):
        raise SystemExit(
            f"skill-usage: searching {transcripts[0].parent} and others failed, "
            "so the counts would be too low"
        )

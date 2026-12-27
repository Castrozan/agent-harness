from __future__ import annotations

import json
import os
import re
import time
from collections import Counter
from pathlib import Path

from named_paths import SECRET, SKIPPED_FOLDERS

DATA = {".json", ".jsonl", ".ndjson"}
ROWS = {".log", ".txt", ".csv", ".tsv", ".output", ".out"}
TABLES = {".csv", ".tsv"}
MOST_DATA = 20_000_000
MOST_FILES = 3_000
WALK_SECONDS = 0.3
HIDDEN_KEY = re.compile(r"token|secret|passw|api.?key|credential|cookie", re.I)
NAMES_SOMETHING = re.compile(
    r"\s*(async )?(def|class|function|export|pub|fn|impl|struct|enum|mod|type|interface)\b|#{1,4} "
)


def clip(text: str, length: int) -> str:
    return text if len(text) <= length else text[: length - 1] + "…"


def shape_under(key: str, value: object, depth: int) -> str:
    if isinstance(value, str) and HIDDEN_KEY.search(key):
        return "hidden"
    return shape(value, depth + 1)


def shape(value, depth: int = 0) -> str:
    if isinstance(value, dict):
        if depth > 3:
            return "{…}"
        shown = [
            f"{clip(key, 40)}: {shape_under(key, item, depth)}"
            for key, item in list(value.items())[:24]
        ]
        rest = len(value) - 24
        return "{" + ", ".join(shown) + (f", … {rest} more" if rest > 0 else "") + "}"
    if isinstance(value, list):
        if not value:
            return "[]"
        first = value[0]
        if isinstance(first, dict):
            merged: dict = {}
            for item in value[:20]:
                if isinstance(item, dict):
                    for key, inner in item.items():
                        if merged.get(key) in (None, "", [], {}):
                            merged[key] = inner
            first = merged
        return f"[{len(value)} × {shape(first, depth + 1)}]"
    return (
        json.dumps(clip(value, 48), ensure_ascii=False)
        if isinstance(value, str)
        else json.dumps(value)
    )


def describe_records(path: Path) -> list[str]:
    kinds: dict[str, dict] = {}
    counts: Counter = Counter()
    with path.open(encoding="utf-8", errors="replace") as lines:
        for line in lines:
            try:
                record = json.loads(line)
            except ValueError:
                counts["(not JSON)"] += 1
                continue
            kind = (
                str(record.get("type", ""))
                if isinstance(record, dict)
                else type(record).__name__
            )
            content = (
                (record.get("message") or {}).get("content")
                if isinstance(record, dict) and isinstance(record.get("message"), dict)
                else None
            )
            if isinstance(content, list) and content and isinstance(content[0], dict):
                kind += " with " + str(content[0].get("type"))
            counts[kind] += 1
            if kind not in kinds or len(kinds[kind]) < len(record):
                kinds[kind] = record
    described = [f"{sum(counts.values())} lines"]
    for kind, count in counts.most_common(7):
        described.append(
            f"{count} × {kind or 'record'}: {clip(shape(kinds.get(kind)), 1100)}"
        )
    return described


def is_text(path: Path) -> bool:
    with path.open("rb") as file:
        return b"\0" not in file.read(4_000)


def describe_data(path: Path) -> list[str]:
    size = path.stat().st_size
    if size > MOST_DATA:
        return [f"{size} bytes"]
    if path.suffix == ".json":
        return [
            f"{size} bytes, "
            + clip(shape(json.loads(path.read_text(encoding="utf-8"))), 5000)
        ]
    if path.suffix in DATA:
        return describe_records(path)
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if path.suffix in TABLES or len(lines) <= 16:
        return [f"{size} bytes, {len(lines)} lines, starting:"] + [
            clip(line, 240) for line in lines[:16]
        ]
    ends = [*lines[:4], f"[{len(lines) - 16} more lines]", *lines[-12:]]
    return [f"{size} bytes, {len(lines)} lines, its start and end:"] + [
        clip(line, 240) for line in ends
    ]


def outline(path: Path) -> list[str]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    named = [
        f"{number}: {clip(line, 140)}"
        for number, line in enumerate(lines, 1)
        if NAMES_SOMETHING.match(line)
    ]
    return [f"{len(lines)} lines, outline with line numbers:"] + named[:160]


def describe_data_folder(path: Path) -> list[str]:
    files: list[Path] = []
    deadline = time.monotonic() + WALK_SECONDS
    for root, folders, names in os.walk(path):
        folders[:] = sorted(name for name in folders if name not in SKIPPED_FOLDERS)
        files += [
            Path(root) / name for name in sorted(names) if not name.startswith(".")
        ]
        if len(files) > MOST_FILES or time.monotonic() > deadline:
            return []
    data = [
        file
        for file in files
        if file.suffix in DATA | ROWS and not SECRET.search(file.name)
    ]
    if not data or len(data) * 2 < len(files):
        return []
    kinds = Counter(file.suffix or "no suffix" for file in files)
    names = " ".join(str(file.relative_to(path)) for file in files)
    sample = max(
        data, key=lambda file: (file.stat().st_size <= MOST_DATA, file.stat().st_size)
    )
    return [
        f"{len(files)} files ({', '.join(f'{count} {kind}' for kind, count in kinds.most_common(4))}): {clip(names, 2500)}",
        f"for example {sample.relative_to(path)}:",
        *describe_data(sample),
    ]

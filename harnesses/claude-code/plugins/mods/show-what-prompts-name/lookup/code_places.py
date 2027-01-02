from __future__ import annotations

import re
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from file_shapes import DATA, ROWS, clip
from named_paths import SECRET

CODE_NAME = re.compile(r"(?<![\w./@:-])[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*(?![\w/@-])")
QUOTED_NAME = re.compile(r"`(-{0,2}[A-Za-z_][\w.:-]{4,60})(?:\(\))?`")
FILE_NAME = re.compile(
    r"\.(py|tsx?|jsx?|mjs|md|json|jsonl|nix|sh|lua|java|sql|ya?ml|toml|txt|log|html|css|com|org|io|net|br)$",
    re.I,
)
TOOL_CALL_ID = re.compile(r"toolu_\w+$")
UNSEARCHED = [
    f":(exclude)*{suffix}" for suffix in sorted((DATA | ROWS | {".lock"}) - {".json"})
]
SEARCH_SECONDS = 0.7
MOST_NAMES = 6
MOST_PLACES = 60
MOST_PLACES_TEXT = 12_000
MOST_COUNTED_FILES = 12
MOST_STATEMENT_LINES = 14


def is_code_name(name: str) -> bool:
    if TOOL_CALL_ID.match(name):
        return False
    joined = re.search(r"[a-z0-9][A-Z]|[A-Za-z0-9][_.:-]\w|^--", name)
    return len(name) > 4 and bool(joined) and not FILE_NAME.search(name)


def named_code(prompt: str) -> list[str]:
    plain = [name for name in CODE_NAME.findall(prompt) if is_code_name(name)]
    quoted = [name for name in QUOTED_NAME.findall(prompt) if is_code_name(name)]
    return list(dict.fromkeys(quoted + plain))[:MOST_NAMES]


def whole_statement(lines: list[str], number: int, name: str) -> list[str]:
    start = lines[number - 1].find(name)
    depth, shown = 0, []
    for line in lines[number - 1 : number - 1 + MOST_STATEMENT_LINES]:
        code = line[start:] if not shown else line
        depth += sum(code.count(c) for c in "([{") - sum(code.count(c) for c in ")]}")
        shown.append(clip(line.rstrip(), 180))
        if depth <= 0:
            break
    return shown


def search(name: str, folder: Path, scopes: list[str], reach: str) -> list[str]:
    options = ["-n", "-I", "-w", "-F", "-z", reach]
    return subprocess.run(
        ["git", "grep", *options, "-e", name, "--", *scopes, *UNSEARCHED],
        cwd=folder,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=SEARCH_SECONDS,
    ).stdout.splitlines()


def lines_with(name: str, folder: Path, scopes: list[str]) -> list[tuple[str, int]]:
    try:
        found = [
            *search(name, folder, scopes, "--recurse-submodules"),
            *search(name, folder, scopes, "--untracked"),
        ]
    except (OSError, subprocess.TimeoutExpired):
        return []
    parts = [line.split("\0", 2) for line in found]
    places = {
        (part[0], int(part[1]))
        for part in parts
        if len(part) == 3 and not SECRET.search(Path(part[0]).name)
    }
    return sorted(places)


def places_of(
    name: str, folder: Path, scopes: list[str], shown_whole: set[Path]
) -> str:
    everywhere = lines_with(name, folder, scopes)
    places = [place for place in everywhere if folder / place[0] not in shown_whole]
    if not places:
        return ""
    where = " and ".join(scopes) if scopes != ["."] else "this folder"
    apart = ", files shown whole left out" if len(places) < len(everywhere) else ""
    heading = f"### `{name}` in {where}{apart}, lines: {len(places)}"
    if len(places) > MOST_PLACES:
        files = Counter(file for file, _ in places).most_common(MOST_COUNTED_FILES)
        counts = [f"{count} {file}" for file, count in files]
        return "\n".join([f"{heading}, most in", *counts])
    shown = [f"{heading}, each statement to its closing bracket"]
    for file in dict.fromkeys(file for file, _ in places):
        lines = (folder / file).read_text(encoding="utf-8", errors="replace")
        shown.append(file)
        for number in [number for other, number in places if other == file]:
            statement = whole_statement(lines.splitlines(), number, name)
            shown += [f"{number + i}: {line}" for i, line in enumerate(statement)]
    return "\n".join(shown)


def describe_named_code(
    prompt: str, folder: Path, paths: list[Path], shown_whole: set[Path]
) -> list[str]:
    folders = [path for path in paths if path.is_dir() and path.is_relative_to(folder)]
    scopes = [str(path.relative_to(folder)) for path in folders] or ["."]
    with ThreadPoolExecutor() as pool:
        found = pool.map(
            lambda name: places_of(name, folder, scopes, shown_whole),
            named_code(prompt),
        )
        texts = sorted(filter(None, found), key=len)
    room, kept = MOST_PLACES_TEXT, []
    for text in texts:
        if len(text) <= room:
            kept.append(text)
            room -= len(text)
    return kept

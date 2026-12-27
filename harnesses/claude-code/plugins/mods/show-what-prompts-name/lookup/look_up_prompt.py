from __future__ import annotations

import json
import sys
from pathlib import Path

from code_places import describe_named_code
from file_shapes import (
    DATA,
    MOST_DATA,
    ROWS,
    describe_data,
    describe_data_folder,
    is_text,
    outline,
)
from named_paths import SECRET, named_paths

MOST_TEXT = 60_000
WHOLE_FILE = 24_000
SMALL_DATA = 4_000


def main() -> None:
    prompt, folder = sys.stdin.read(), Path(sys.argv[1]).absolute()
    to_read, described, length = [], [], 0
    paths = named_paths(prompt, folder)
    for path in paths:
        is_agent_transcript = path.suffix == ".output" and path.is_symlink()
        if is_agent_transcript or any(SECRET.search(part) for part in path.parts[-3:]):
            continue
        try:
            size = path.stat().st_size
            if path.is_dir():
                lines = describe_data_folder(path)
            elif path.suffix in DATA | ROWS and size > SMALL_DATA:
                lines = describe_data(path)
            elif size and is_text(path) and size <= WHOLE_FILE:
                if length + size <= MOST_TEXT:
                    to_read.append(str(path))
                    length += size
                continue
            else:
                lines = (
                    outline(path) if size and size < MOST_DATA and is_text(path) else []
                )
        except (OSError, ValueError, RecursionError):
            continue
        text = f"### {path}\n" + "\n".join(lines)
        if lines and length + len(text) <= MOST_TEXT:
            described.append(text)
            length += len(text)
    described += describe_named_code(
        prompt, folder, paths, {Path(path) for path in to_read}
    )
    print(json.dumps({"read": to_read, "described": described}, ensure_ascii=False))


if __name__ == "__main__":
    main()

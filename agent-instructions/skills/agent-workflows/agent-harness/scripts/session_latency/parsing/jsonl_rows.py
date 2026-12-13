import json
from collections.abc import Callable, Iterator
from typing import Any

JsonRow = dict[str, Any]


def read_json_rows(path: str, accepts_line: Callable[[str], bool]) -> Iterator[JsonRow]:
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if not accepts_line(line):
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue

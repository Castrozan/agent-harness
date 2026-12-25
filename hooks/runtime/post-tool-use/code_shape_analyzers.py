from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import NamedTuple

ANALYZER_TIMEOUT_SECONDS = 5
MAXIMUM_NESTED_BLOCKS = 4
MAXIMUM_COMPLEXITY = 10
PYTHON_EXTENSIONS = frozenset({".py"})
JAVASCRIPT_EXTENSIONS = frozenset(
    {".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs"}
)
SCORE_PATTERN = re.compile(r"\((\d+) > \d+\)|complexity of (\d+)")
BIOME_CONFIGURATION = {
    "root": True,
    "formatter": {"enabled": False},
    "assist": {"enabled": False},
    "linter": {
        "rules": {
            "recommended": False,
            "complexity": {
                "noExcessiveCognitiveComplexity": {
                    "level": "error",
                    "options": {"maxAllowedComplexity": MAXIMUM_COMPLEXITY},
                }
            },
        }
    },
}


class ShapeFinding(NamedTuple):
    relative_path: str
    line: int
    rule: str
    message: str
    score: int


def _score(message: str) -> int:
    match = SCORE_PATTERN.search(message)
    return int(match[1] or match[2]) if match else 1


def _analyzer_report(command: list[str], directory: Path):
    completed = subprocess.run(
        command,
        cwd=directory,
        capture_output=True,
        text=True,
        timeout=ANALYZER_TIMEOUT_SECONDS,
    )
    return json.loads(completed.stdout)


def _python_findings(directory: Path) -> list[ShapeFinding]:
    command = [
        os.environ.get("DOTFILES_CODE_SHAPE_RUFF", "ruff"),
        "check",
        "--isolated",
        "--preview",
        "--no-cache",
        "--select=C901,PLR1702,SIM102,SIM117",
        f"--config=lint.pylint.max-nested-blocks={MAXIMUM_NESTED_BLOCKS}",
        f"--config=lint.mccabe.max-complexity={MAXIMUM_COMPLEXITY}",
        "--output-format=json",
        ".",
    ]
    return [
        ShapeFinding(
            os.path.relpath(entry["filename"], directory.resolve()),
            entry["location"]["row"],
            entry["code"],
            entry["message"],
            _score(entry["message"]),
        )
        for entry in _analyzer_report(command, directory)
        if entry["code"] in {"C901", "PLR1702", "SIM102", "SIM117"}
    ]


def _javascript_findings(directory: Path) -> list[ShapeFinding]:
    (directory / "biome.json").write_text(json.dumps(BIOME_CONFIGURATION))
    command = [
        os.environ.get("DOTFILES_CODE_SHAPE_BIOME", "biome"),
        "lint",
        "--max-diagnostics=none",
        "--reporter=json",
        ".",
    ]
    return [
        ShapeFinding(
            entry["location"]["path"],
            entry["location"]["start"]["line"],
            "noExcessiveCognitiveComplexity",
            entry["message"],
            _score(entry["message"]),
        )
        for entry in _analyzer_report(command, directory)["diagnostics"]
        if entry["category"] == "lint/complexity/noExcessiveCognitiveComplexity"
    ]


def analyzer_for(file_path: str):
    extension = Path(file_path).suffix.lower()
    if extension in PYTHON_EXTENSIONS:
        return _python_findings
    if extension in JAVASCRIPT_EXTENSIONS:
        return _javascript_findings
    return None

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import NamedTuple

JAVASCRIPT_EXTENSIONS = frozenset(
    {".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs"}
)
ANALYZER_TIMEOUT_SECONDS = 5
MAXIMUM_NESTED_BLOCKS = 4
MAXIMUM_COMPLEXITY = 10
SCORE_PATTERN = re.compile(r"\((\d+) > \d+\)|complexity of (\d+)")
COGNITIVE_COMPLEXITY_RULES = {
    "noExcessiveCognitiveComplexity": {
        "level": "error",
        "options": {"maxAllowedComplexity": MAXIMUM_COMPLEXITY},
    }
}


class ShapeFinding(NamedTuple):
    relative_path: str
    line: int
    rule: str
    message: str
    score: int
    source: str = ""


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


def _biome_configuration(group: str, rules: dict) -> str:
    return json.dumps(
        {
            "root": True,
            "formatter": {"enabled": False},
            "assist": {"enabled": False},
            "linter": {"rules": {"recommended": False, group: rules}},
        }
    )


def biome_findings(
    directory: Path, group: str, rules: dict, target: str = "."
) -> list[ShapeFinding]:
    (directory / "biome.json").write_text(_biome_configuration(group, rules))
    command = [
        os.environ.get("DOTFILES_CODE_SHAPE_BIOME", "biome"),
        "lint",
        "--max-diagnostics=none",
        "--reporter=json",
        target,
    ]
    categories = {f"lint/{group}/{rule}" for rule in rules}
    return [
        ShapeFinding(
            entry["location"]["path"],
            entry["location"]["start"]["line"],
            entry["category"].rpartition("/")[2],
            entry["message"],
            _score(entry["message"]),
        )
        for entry in _analyzer_report(command, directory)["diagnostics"]
        if entry["category"] in categories
    ]


def _javascript_findings(directory: Path) -> list[ShapeFinding]:
    return biome_findings(directory, "complexity", COGNITIVE_COMPLEXITY_RULES)


def shape_findings(directory: Path, extension: str) -> list[ShapeFinding]:
    if extension == ".py":
        return _python_findings(directory)
    if extension in JAVASCRIPT_EXTENSIONS:
        return _javascript_findings(directory)
    return []

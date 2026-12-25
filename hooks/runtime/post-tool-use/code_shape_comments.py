from __future__ import annotations

import json
import os
import re
import subprocess
from collections import Counter
from pathlib import Path

from code_shape_analyzers import ANALYZER_TIMEOUT_SECONDS, ShapeFinding

COMMENT_RULE = "comment"
MAXIMUM_QUOTED_CHARACTERS = 80
COMMENT_THINNING_FACTOR = 4
COMMENT_KINDS_BY_LANGUAGE = {
    "Python": ("comment",),
    "Bash": ("comment",),
    "Nix": ("comment",),
    "Lua": ("comment",),
    "JavaScript": ("comment",),
    "TypeScript": ("comment",),
    "Tsx": ("comment",),
    "Rust": ("line_comment", "block_comment"),
    "Java": ("line_comment", "block_comment"),
    "Swift": ("comment", "multiline_comment"),
}
DOCSTRING_RULE = {
    "kind": "expression_statement",
    "has": {"kind": "string", "nthChild": 1},
    "nthChild": {"position": 1, "ofRule": {"not": {"kind": "comment"}}},
    "any": [
        {"inside": {"kind": "module"}},
        {
            "inside": {
                "kind": "block",
                "inside": {
                    "any": [
                        {"kind": "function_definition"},
                        {"kind": "class_definition"},
                    ]
                },
            }
        },
    ],
}
TOOL_DIRECTIVE = re.compile(
    r"^#!|^(?:#|//+!?|/\*+|--)\s*(?:"
    r"-\*-|[@#]\w|<reference\b|==/?UserScript==|SAFETY:"
    r"|(?:ast-grep-ignore|biome-ignore|eslint|oxlint|prettier-ignore|shellcheck"
    r"|swift-tools-version|fmt|isort|mypy|noqa|nosec|pragma|pyright|ruff|type)\b[-:\s]"
    r"|(?:noqa|nosec|prettier-ignore|ast-grep-ignore)\s*$"
    r"|(?:Code )?[Gg]enerated by\b)"
)


def _inline_rules() -> str:
    rules = [
        {
            "id": f"{language}-comment",
            "language": language,
            "rule": {"any": [{"kind": kind} for kind in kinds]},
        }
        for language, kinds in COMMENT_KINDS_BY_LANGUAGE.items()
    ]
    rules.append(
        {"id": "Python-docstring", "language": "Python", "rule": DOCSTRING_RULE}
    )
    return "\n---\n".join(json.dumps(rule) for rule in rules)


def _comment_finding(match: dict) -> ShapeFinding:
    text = match["text"].strip()
    return ShapeFinding(
        match["file"],
        match["range"]["start"]["line"] + 1,
        COMMENT_RULE,
        text.splitlines()[0][:MAXIMUM_QUOTED_CHARACTERS],
        1,
        text,
    )


def _line_counts(contents: bytes) -> Counter[bytes]:
    return Counter(filter(None, map(bytes.strip, contents.splitlines())))


def allowed_new_comments(
    committed: bytes, current: bytes, committed_comments: int
) -> int:
    committed_lines = _line_counts(committed)
    added_lines = (_line_counts(current) - committed_lines).total()
    return (added_lines * committed_comments) // (
        COMMENT_THINNING_FACTOR * max(1, committed_lines.total())
    )


def comment_findings(directory: Path) -> list[ShapeFinding]:
    completed = subprocess.run(
        [
            os.environ.get("DOTFILES_CODE_SHAPE_AST_GREP", "ast-grep"),
            "scan",
            "--inline-rules",
            _inline_rules(),
            "--json=stream",
            ".",
        ],
        cwd=directory,
        capture_output=True,
        text=True,
        timeout=ANALYZER_TIMEOUT_SECONDS,
    )
    matches = map(json.loads, completed.stdout.splitlines())
    return [
        _comment_finding(match)
        for match in matches
        if not TOOL_DIRECTIVE.match(match["text"].strip())
    ]

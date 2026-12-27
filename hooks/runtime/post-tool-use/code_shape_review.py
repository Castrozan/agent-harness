from __future__ import annotations

import tempfile
from collections import defaultdict
from pathlib import Path
from typing import NamedTuple

from code_shape_advice import advice_text
from code_shape_analyzers import JAVASCRIPT_EXTENSIONS, ShapeFinding, shape_findings
from code_shape_comments import (
    COMMENT_RULE,
    allowed_new_comments,
    comment_findings,
)
from code_shape_cycles import import_cycles_before_and_after
from code_shape_git import committed_contents, run_git
from session_scoped_path_ledger import (
    append_path_to_session_ledger,
    read_session_ledger,
)

REPORTED_LEDGER_NAME = "code-shape-reported"
NOT_IGNORED_EXIT_CODE = 1
UNOWNED_DIRECTORY_NAMES = frozenset({"node_modules", "vendor"})


def _is_owned_source(file_path: Path) -> bool:
    if not file_path.is_file() or ".min." in file_path.name:
        return False
    if UNOWNED_DIRECTORY_NAMES.intersection(file_path.parts):
        return False
    ignored = run_git(file_path.parent, "check-ignore", "--quiet", "--", file_path.name)
    return ignored.returncode == NOT_IGNORED_EXIT_CODE


def _with_source(findings: list[ShapeFinding], contents: bytes) -> list[ShapeFinding]:
    lines = contents.decode("utf-8", "replace").split("\n")
    return [
        finding._replace(source=finding.source or lines[finding.line - 1].strip())
        for finding in findings
    ]


def _scores_by_identity(
    findings: list[ShapeFinding],
) -> dict[tuple[str, str], list[ShapeFinding]]:
    grouped = defaultdict(list)
    for finding in findings:
        grouped[(finding.rule, finding.source)].append(finding)
    for group in grouped.values():
        group.sort(key=lambda finding: finding.score, reverse=True)
    return grouped


def _worsened(
    before: list[ShapeFinding], after: list[ShapeFinding]
) -> list[ShapeFinding]:
    committed = _scores_by_identity(before)
    worsened = []
    for identity, current in _scores_by_identity(after).items():
        previous_scores = [finding.score for finding in committed.get(identity, [])]
        previous_scores += [0] * (len(current) - len(previous_scores))
        worsened += [
            finding
            for finding, previous in zip(current, previous_scores, strict=False)
            if finding.score > previous
        ]
    return sorted(worsened, key=lambda finding: finding.line)


def _findings_before_and_after(
    file_name: str, committed: bytes, current: bytes
) -> tuple[list[ShapeFinding], list[ShapeFinding]]:
    with tempfile.TemporaryDirectory() as temporary_directory:
        directory = Path(temporary_directory)
        for version, contents in (("before", committed), ("after", current)):
            (directory / version).mkdir()
            (directory / version / file_name).write_bytes(contents)
        extension = Path(file_name).suffix.lower()
        findings = comment_findings(directory) + shape_findings(directory, extension)
    return (
        [finding for finding in findings if _is_in_version(finding, "before")],
        [finding for finding in findings if _is_in_version(finding, "after")],
    )


def _is_in_version(finding: ShapeFinding, version: str) -> bool:
    return Path(finding.relative_path).parts[0] == version


class IntroducedShape(NamedTuple):
    findings: list[ShapeFinding]
    allowed_comments: int


def _comment_count(findings: list[ShapeFinding]) -> int:
    return sum(finding.rule == COMMENT_RULE for finding in findings)


def _without_allowed_comments(
    findings: list[ShapeFinding], allowed_comments: int
) -> list[ShapeFinding]:
    if _comment_count(findings) > allowed_comments:
        return findings
    return [finding for finding in findings if finding.rule != COMMENT_RULE]


def introduced_shape(file_path: Path) -> IntroducedShape:
    committed, current = committed_contents(file_path), file_path.read_bytes()
    if committed == current:
        return IntroducedShape([], 0)
    before, after = _findings_before_and_after(file_path.name, committed, current)
    allowed_comments = allowed_new_comments(committed, current, _comment_count(before))
    if file_path.suffix.lower() in JAVASCRIPT_EXTENSIONS:
        cycles_before, cycles_after = import_cycles_before_and_after(file_path)
        before, after = before + cycles_before, after + cycles_after
    worsened = _worsened(_with_source(before, committed), _with_source(after, current))
    return IntroducedShape(
        _without_allowed_comments(worsened, allowed_comments), allowed_comments
    )


def _unreported(
    session_id: str, file_path: Path, findings: list[ShapeFinding]
) -> list[ShapeFinding]:
    reported = set(read_session_ledger(REPORTED_LEDGER_NAME, session_id))
    fresh = []
    for finding in findings:
        source = " ".join(finding.source.split())
        entry = f"{file_path}\t{finding.rule}\t{finding.score}\t{source}"
        if entry not in reported:
            append_path_to_session_ledger(REPORTED_LEDGER_NAME, session_id, entry)
            fresh.append(finding)
    return fresh


def advice_for(session_id: str, file_path: Path) -> str | None:
    if not _is_owned_source(file_path):
        return None
    introduced = introduced_shape(file_path)
    fresh = _unreported(session_id, file_path, introduced.findings)
    return advice_text(file_path, fresh, introduced.allowed_comments) if fresh else None

from __future__ import annotations

import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path

from changed_file_paths import collect_changed_file_paths
from code_shape_analyzers import ShapeFinding, analyzer_for
from hook_dispatch import HandlerResult
from session_scoped_path_ledger import (
    append_path_to_session_ledger,
    read_session_ledger,
)

REPORTED_LEDGER_NAME = "code-shape-reported"
GIT_TIMEOUT_SECONDS = 5
NOT_IGNORED_EXIT_CODE = 1
UNOWNED_DIRECTORY_NAMES = frozenset({"node_modules", "vendor"})


def _git(file_path: Path, *arguments: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        ["git", "-C", str(file_path.parent), *arguments],
        capture_output=True,
        timeout=GIT_TIMEOUT_SECONDS,
    )


def _is_owned_source(file_path: Path) -> bool:
    if not file_path.is_file() or ".min." in file_path.name:
        return False
    if UNOWNED_DIRECTORY_NAMES.intersection(file_path.parts):
        return False
    ignored = _git(file_path, "check-ignore", "--quiet", "--", file_path.name)
    return ignored.returncode == NOT_IGNORED_EXIT_CODE


def _committed_contents(file_path: Path) -> bytes:
    committed = _git(file_path, "show", f"HEAD:./{file_path.name}")
    return committed.stdout if committed.returncode == 0 else b""


def _scores_by_identity(
    findings: list[ShapeFinding], contents: bytes
) -> dict[tuple[str, str], list[ShapeFinding]]:
    lines = contents.decode("utf-8", "replace").split("\n")
    grouped = defaultdict(list)
    for finding in findings:
        grouped[(finding.rule, lines[finding.line - 1].strip())].append(finding)
    for group in grouped.values():
        group.sort(key=lambda finding: finding.score, reverse=True)
    return grouped


def _worsened(
    before: dict[tuple[str, str], list[ShapeFinding]],
    after: dict[tuple[str, str], list[ShapeFinding]],
) -> list[ShapeFinding]:
    worsened = []
    for identity, current in after.items():
        previous_scores = [finding.score for finding in before.get(identity, [])]
        previous_scores += [0] * (len(current) - len(previous_scores))
        worsened += [
            finding
            for finding, previous in zip(current, previous_scores, strict=False)
            if finding.score > previous
        ]
    return sorted(worsened, key=lambda finding: finding.line)


def introduced_findings(file_path: Path, analyze) -> list[ShapeFinding]:
    before, after = _committed_contents(file_path), file_path.read_bytes()
    with tempfile.TemporaryDirectory() as temporary_directory:
        directory = Path(temporary_directory)
        for version, contents in (("before", before), ("after", after)):
            (directory / version).mkdir()
            (directory / version / file_path.name).write_bytes(contents)
        findings = analyze(directory)
    return _worsened(
        *(
            _scores_by_identity(
                [
                    finding
                    for finding in findings
                    if Path(finding.relative_path).parts[0] == version
                ],
                contents,
            )
            for version, contents in (("before", before), ("after", after))
        )
    )


def _unreported(
    session_id: str, file_path: Path, findings: list[ShapeFinding]
) -> list[ShapeFinding]:
    reported = set(read_session_ledger(REPORTED_LEDGER_NAME, session_id))
    source_lines = file_path.read_text("utf-8", "replace").split("\n")
    fresh = []
    for finding in findings:
        source_line = source_lines[finding.line - 1].strip()
        entry = f"{file_path}\t{finding.rule}\t{finding.score}\t{source_line}"
        if entry not in reported:
            append_path_to_session_ledger(REPORTED_LEDGER_NAME, session_id, entry)
            fresh.append(finding)
    return fresh


def _advice(file_path: Path, findings: list[ShapeFinding]) -> str:
    listed = "\n".join(
        f"- {file_path}:{finding.line} {finding.message}" for finding in findings
    )
    return (
        f"This edit made code harder to read:\n{listed}\n"
        "Before you finish, restructure what this edit added: early returns, flat "
        "conditions, or functions named for what they do. If it is clearer as it "
        "stands, say why in your reply."
    )


def _advice_for(session_id: str, file_path: Path) -> str | None:
    analyze = analyzer_for(str(file_path))
    if analyze is None or not _is_owned_source(file_path):
        return None
    fresh = _unreported(session_id, file_path, introduced_findings(file_path, analyze))
    return _advice(file_path, fresh) if fresh else None


def handle(hook_input: dict) -> HandlerResult | None:
    session_id = hook_input.get("session_id", "")
    advice = [
        _advice_for(session_id, Path(changed_path))
        for changed_path in collect_changed_file_paths(hook_input)
    ]
    combined = "\n\n".join(filter(None, advice))
    return HandlerResult(additional_context=combined) if combined else None

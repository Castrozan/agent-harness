from __future__ import annotations

from pathlib import Path

from code_shape_analyzers import ShapeFinding
from code_shape_comments import COMMENT_RULE
from code_shape_cycles import CYCLE_RULE

MAXIMUM_LISTED_FINDINGS = 10
SHAPE_ADVICE = (
    "This edit made code harder to read:",
    "Before you finish, restructure what this edit added: early returns, flat "
    "conditions, or functions named for what they do. If it is clearer as it "
    "stands, say why in your reply.",
)
ADVICE_BY_RULE = {
    COMMENT_RULE: (
        "This edit added comments:",
        "Delete every one of them in your next edit, even if the rest of the file is "
        "commented. If one holds a reason the code cannot show, move it to a name, a "
        "test or the commit message. Keep only a comment the user asked for, one you "
        "moved, or one a tool reads, and name each comment you keep in your reply.",
    ),
    CYCLE_RULE: (
        "This edit made files import each other in a circle:",
        "Before you finish, break the circle: move what both files need into a third "
        "one, or pass it in. If it must stay, say why in your reply.",
    ),
}


def _listed(file_path: Path, findings: list[ShapeFinding]) -> str:
    lines = [
        f"- {file_path}:{finding.line} {finding.message}"
        for finding in findings[:MAXIMUM_LISTED_FINDINGS]
    ]
    unlisted = len(findings) - len(lines)
    return "\n".join(lines + [f"- and {unlisted} more"] * bool(unlisted))


def advice_text(file_path: Path, findings: list[ShapeFinding]) -> str:
    findings_by_advice: dict[tuple[str, str], list[ShapeFinding]] = {}
    for finding in findings:
        advice = ADVICE_BY_RULE.get(finding.rule, SHAPE_ADVICE)
        findings_by_advice.setdefault(advice, []).append(finding)
    return "\n\n".join(
        f"{problem}\n{_listed(file_path, listed)}\n{remedy}"
        for (problem, remedy), listed in findings_by_advice.items()
    )

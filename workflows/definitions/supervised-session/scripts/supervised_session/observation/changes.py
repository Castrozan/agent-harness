import subprocess
from pathlib import Path

from supervised_session.observation.redaction import redact

GIT_TIMEOUT_SECONDS = 30
DIFF_LINE_LIMIT = 200
UNTRACKED_PREFIX = "?? "


def run_git(root: Path, *arguments: str) -> str:
    try:
        completed = subprocess.run(
            ["git", *arguments],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return completed.stdout


def head_commit(root: Path) -> str:
    return run_git(root, "rev-parse", "--verify", "--quiet", "HEAD").strip()


def untracked_files(root: Path, files: list[str]) -> list[str]:
    status = run_git(
        root, "status", "--porcelain", "--untracked-files=all", "--", *files
    )
    return [
        line[len(UNTRACKED_PREFIX) :]
        for line in status.splitlines()
        if line.startswith(UNTRACKED_PREFIX)
    ]


def capped(lines: list[str], limit: int) -> list[str]:
    if len(lines) <= limit:
        return lines
    return [*lines[:limit], f"... {len(lines) - limit} more lines"]


def change_lines(root: Path, baseline_commit: str, files: list[str]) -> list[str]:
    baseline = baseline_commit or "HEAD"
    heading = (
        []
        if baseline_commit
        else ["  no baseline recorded for this session: uncommitted changes only"]
    )
    summary = run_git(root, "diff", baseline, "--stat", "--", *files).splitlines()
    tracked = run_git(root, "diff", baseline, "--", *files).splitlines()
    created = [
        line
        for path in untracked_files(root, files)
        for line in run_git(
            root, "diff", "--no-index", "--", "/dev/null", path
        ).splitlines()
    ]
    changed = [*summary, *tracked, *created]
    if not changed:
        return [*heading, "  no change against the baseline yet"]
    return [*heading, *(redact(line) for line in capped(changed, DIFF_LINE_LIMIT))]

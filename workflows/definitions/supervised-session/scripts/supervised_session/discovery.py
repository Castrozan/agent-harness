import shlex
import subprocess
from pathlib import Path

RULE_FILES = ("CLAUDE.md", "AGENTS.md")
INLINE_SOURCE_BUDGET = 40_000
SOURCE_SUFFIXES = (".py", ".sh", ".toml", ".md")
LANE_CHECK_TIMEOUT_SECONDS = 180
WHOLE_CHECK_TIMEOUT_SECONDS = 300
CHECK_OUTPUT_LINES = 40


def capture(root: Path, command: list[str], timeout: float = 300) -> str:
    completed = subprocess.run(
        command, cwd=root, capture_output=True, text=True, timeout=timeout, check=False
    )
    return (completed.stdout + completed.stderr).strip()


def run_check(root: Path, check: str, timeout_seconds: int) -> tuple[bool, str]:
    if not check:
        return True, "no check"
    try:
        words = shlex.split(check)
        completed = subprocess.run(
            words,
            cwd=root,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
    except ValueError as error:
        return False, f"check is not a valid command line: {error}"
    except FileNotFoundError:
        return False, f"check executable not found: {words[0]}"
    except subprocess.TimeoutExpired:
        return False, f"check timed out after {timeout_seconds} seconds"
    return completed.returncode == 0, completed.stdout + completed.stderr


def tracked_files(root: Path) -> list[str]:
    return [line for line in capture(root, ["git", "ls-files"]).splitlines() if line]


def section(title: str, body: str) -> str:
    return f"## {title}\n\n{body.strip() or '(none)'}\n"


def render_sources(root: Path, files: list[str]) -> str:
    readable = [
        name
        for name in files
        if name.endswith(SOURCE_SUFFIXES)
        and name not in RULE_FILES
        and (root / name).is_file()
    ]
    if sum((root / name).stat().st_size for name in readable) > INLINE_SOURCE_BUDGET:
        return "Too large to inline. Read the files you need."
    return "\n\n".join(
        f"### {name}\n\n```\n{(root / name).read_text()}\n```" for name in readable
    )


def check_run_sections(root: Path, check: str) -> list[str]:
    if not check:
        return []
    _, output = run_check(root, check, WHOLE_CHECK_TIMEOUT_SECONDS)
    return [section("Check run", "\n".join(output.splitlines()[-CHECK_OUTPUT_LINES:]))]


def build_context(root: Path, check: str) -> str:
    files = tracked_files(root)
    rules = "\n\n".join(
        (root / name).read_text() for name in RULE_FILES if (root / name).exists()
    )
    return "\n".join(
        [
            section("Project rules", rules),
            section("Tracked files", "\n".join(files[:300])),
            *check_run_sections(root, check),
            section("File contents", render_sources(root, files)),
        ]
    )

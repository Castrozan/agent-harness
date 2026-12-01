from pathlib import Path

FINAL_CHECK_LOG = "final"


def check_log_path(state_directory: Path, name: str) -> Path:
    return state_directory / "checks" / f"{name}.log"


def check_headline(attempt: int, passed: bool, check: str) -> str:
    outcome = "passed" if passed else "failed"
    return f"attempt {attempt} {outcome}: {check or 'no check'}"


def write_check_log(
    state_directory: Path,
    name: str,
    attempt: int,
    passed: bool,
    check: str,
    output: str,
) -> None:
    path = check_log_path(state_directory, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"{check_headline(attempt, passed, check)}\n{output.rstrip()}\n")


def read_check_log(state_directory: Path, name: str) -> str:
    path = check_log_path(state_directory, name)
    return path.read_text() if path.exists() else ""

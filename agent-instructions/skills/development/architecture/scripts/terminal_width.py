import os
import subprocess

COLUMNS_WITHOUT_TERMINAL = 100
COLUMNS_RESERVED_BY_HARNESS = 8
PROCESS_LOOKUP_TIMEOUT_SECONDS = 5


def _parent_and_terminal(process: int) -> list[str]:
    return subprocess.run(
        ["ps", "-o", "ppid=,tty=", "-p", str(process)],
        capture_output=True,
        text=True,
        timeout=PROCESS_LOOKUP_TIMEOUT_SECONDS,
    ).stdout.split()[:2]


def _terminal_columns(terminal: str) -> int:
    if terminal.startswith("?"):
        return 0
    descriptor = os.open(f"/dev/{terminal}", os.O_RDONLY | os.O_NOCTTY)
    try:
        return os.get_terminal_size(descriptor).columns
    finally:
        os.close(descriptor)


def _nearest_terminal_columns() -> int:
    process = os.getpid()
    while process > 1:
        parent, terminal = _parent_and_terminal(process)
        columns = _terminal_columns(terminal)
        if columns:
            return columns
        process = int(parent)
    return COLUMNS_WITHOUT_TERMINAL


def usable_columns() -> int:
    try:
        columns = _nearest_terminal_columns()
    except (OSError, ValueError, subprocess.TimeoutExpired):
        columns = COLUMNS_WITHOUT_TERMINAL
    return columns - COLUMNS_RESERVED_BY_HARNESS


if __name__ == "__main__":
    print(usable_columns())

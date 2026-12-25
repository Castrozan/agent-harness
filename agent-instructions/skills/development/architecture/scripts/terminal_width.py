import os
import subprocess

COLUMNS_WITHOUT_TERMINAL = 100
COLUMNS_RESERVED_BY_HARNESS = 8


def usable_columns() -> int:
    process = os.getpid()
    while process > 1:
        try:
            fields = subprocess.run(
                ["ps", "-o", "ppid=,tty=", "-p", str(process)],
                capture_output=True,
                text=True,
            ).stdout.split()
        except OSError:
            break
        if len(fields) < 2:
            break
        parent, terminal = fields[0], fields[1]
        if not terminal.startswith("?"):
            try:
                descriptor = os.open(f"/dev/{terminal}", os.O_RDONLY | os.O_NOCTTY)
            except OSError:
                break
            try:
                columns = os.get_terminal_size(descriptor).columns
            finally:
                os.close(descriptor)
            if columns:
                return columns - COLUMNS_RESERVED_BY_HARNESS
        process = int(parent)
    return COLUMNS_WITHOUT_TERMINAL - COLUMNS_RESERVED_BY_HARNESS


if __name__ == "__main__":
    print(usable_columns())

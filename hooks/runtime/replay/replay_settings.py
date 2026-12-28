from __future__ import annotations


def setting_number(name: str) -> int:
    import subprocess

    completed = subprocess.run(
        ["replay", "config", name],
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        raise ValueError(completed.stderr.strip())
    return int(completed.stdout)

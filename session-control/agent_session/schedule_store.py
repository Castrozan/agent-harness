from __future__ import annotations

import fcntl
import hashlib
import json
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .schedule_trigger import ScheduleRefused

SCHEDULES = Path.home() / ".local/state/agent-session/schedules"
LOCKS = SCHEDULES.with_name("schedule-locks")


def _path(name: str) -> Path:
    return SCHEDULES / f"{name}.json"


def log_path(name: str) -> Path:
    return SCHEDULES / f"{name}.log"


def save(schedule: dict) -> None:
    SCHEDULES.mkdir(parents=True, exist_ok=True)
    path = _path(schedule["name"])
    partial = path.with_suffix(".partial")
    partial.write_text(json.dumps(schedule, indent=2))
    partial.chmod(0o600)
    partial.replace(path)


def load(name: str) -> dict:
    try:
        return json.loads(_path(name).read_text())
    except FileNotFoundError:
        raise ScheduleRefused(
            f"no schedule is named {name}; see 'agent-session schedule list'"
        ) from None


def forget(name: str) -> None:
    _path(name).unlink(missing_ok=True)
    log_path(name).unlink(missing_ok=True)


def every_schedule() -> list[dict]:
    return [json.loads(path.read_text()) for path in sorted(SCHEDULES.glob("*.json"))]


def names_for(identifier: str) -> list[str]:
    return [
        schedule["name"]
        for schedule in every_schedule()
        if schedule["identifier"] == identifier
    ]


@contextmanager
def one_delivery_at_a_time(identifier: str) -> Iterator[None]:
    LOCKS.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(identifier.encode()).hexdigest()[:2]
    with (LOCKS / digest).open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield

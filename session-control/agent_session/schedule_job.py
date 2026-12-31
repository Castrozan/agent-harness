from __future__ import annotations

import os
import platform
import plistlib
import subprocess
from pathlib import Path

from .schedule_trigger import ScheduleRefused, launchd_calendar, systemd_calendar

IS_MACOS = platform.system() == "Darwin"
LAUNCH_AGENTS = Path.home() / "Library/LaunchAgents"
SYSTEMD_UNITS = Path.home() / ".config/systemd/user"
PROFILE_PROGRAMS = f"/etc/profiles/per-user/{Path.home().name}/bin"
SEARCH_PATH = ":".join(
    [
        PROFILE_PROGRAMS,
        "/run/current-system/sw/bin",
        f"{Path.home()}/.local/bin",
        "/opt/homebrew/bin",
        "/usr/local/bin",
        "/usr/bin",
        "/bin",
        "/usr/sbin",
        "/sbin",
    ]
)


def _run(*command: str) -> None:
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        raise ScheduleRefused(
            completed.stderr.strip()
            or f"{' '.join(command)} exited with status {completed.returncode}"
        )


def _job_command(name: str) -> list[str]:
    return [f"{PROFILE_PROGRAMS}/agent-session", "schedule", "job", name]


def _label(name: str) -> str:
    return f"com.dotfiles.agent-session-{name}"


def _install_launchd(name: str, trigger: dict, log: Path) -> None:
    job = {
        "Label": _label(name),
        "ProgramArguments": _job_command(name),
        "EnvironmentVariables": {"PATH": SEARCH_PATH},
        "RunAtLoad": trigger["kind"] != "cron",
        "StandardOutPath": str(log),
        "StandardErrorPath": str(log),
    }
    if trigger["kind"] != "when":
        job["StartCalendarInterval"] = launchd_calendar(trigger)
    LAUNCH_AGENTS.mkdir(parents=True, exist_ok=True)
    path = LAUNCH_AGENTS / f"{_label(name)}.plist"
    path.write_bytes(plistlib.dumps(job))
    _run("/bin/launchctl", "bootstrap", f"gui/{os.getuid()}", str(path))


def _install_systemd(name: str, trigger: dict) -> None:
    unit = f"agent-session-{name}"
    service = (
        f"[Unit]\nDescription=Scheduled agent session {name}\n\n"
        f"[Service]\nType=exec\nEnvironment=PATH={SEARCH_PATH}\n"
        f"ExecStart={' '.join(_job_command(name))}\n"
    )
    enabled = f"{unit}.timer"
    if trigger["kind"] == "when":
        enabled = f"{unit}.service"
        service += "\n[Install]\nWantedBy=default.target\n"
    SYSTEMD_UNITS.mkdir(parents=True, exist_ok=True)
    (SYSTEMD_UNITS / f"{unit}.service").write_text(service)
    if trigger["kind"] != "when":
        (SYSTEMD_UNITS / f"{unit}.timer").write_text(
            f"[Unit]\nDescription=Schedule of agent session {name}\n\n"
            f"[Timer]\nOnCalendar={systemd_calendar(trigger)}\n"
            "AccuracySec=1s\nPersistent=true\n\n"
            "[Install]\nWantedBy=timers.target\n"
        )
    _run("systemctl", "--user", "daemon-reload")
    _run("systemctl", "--user", "enable", "--now", enabled)


def install(name: str, trigger: dict, log: Path) -> None:
    if IS_MACOS:
        _install_launchd(name, trigger, log)
    else:
        _install_systemd(name, trigger)


def uninstall(name: str, from_inside_the_job: bool) -> None:
    if IS_MACOS:
        (LAUNCH_AGENTS / f"{_label(name)}.plist").unlink(missing_ok=True)
        subprocess.run(
            ["/bin/launchctl", "bootout", f"gui/{os.getuid()}/{_label(name)}"],
            capture_output=True,
            check=False,
        )
        return
    unit = f"agent-session-{name}"
    timer = SYSTEMD_UNITS / f"{unit}.timer"
    service = SYSTEMD_UNITS / f"{unit}.service"
    if timer.exists():
        _run("systemctl", "--user", "disable", "--now", timer.name)
    elif service.exists():
        _run("systemctl", "--user", "disable", service.name)
    if not from_inside_the_job:
        subprocess.run(
            ["systemctl", "--user", "stop", service.name],
            capture_output=True,
            check=False,
        )
    timer.unlink(missing_ok=True)
    service.unlink(missing_ok=True)
    _run("systemctl", "--user", "daemon-reload")

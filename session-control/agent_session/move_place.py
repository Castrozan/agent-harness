from __future__ import annotations

import json
import os
import platform
import re
import shlex
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

SSH_COMMAND = (
    "ssh",
    "-o",
    "BatchMode=yes",
    "-o",
    "ConnectTimeout=20",
    "-o",
    "ConnectionAttempts=3",
    "-o",
    "ServerAliveInterval=15",
    "-o",
    "ControlMaster=auto",
    "-o",
    "ControlPath=~/.ssh/agent-session-%C",
    "-o",
    "ControlPersist=60",
)
REMOTE_PATH_SCRIPT = (
    'export PATH="/etc/profiles/per-user/$USER/bin:/run/current-system/sw/bin:$PATH"; '
)
TEMPORARY_DIRECTORY_BY_SYSTEM = {"Darwin": "/private/tmp", "Linux": "/tmp"}
SEND_SCRIPT = """
set -o pipefail
cd "$1" && shift
COPYFILE_DISABLE=1 find "$@" ! -type s ! -type p -print0 |
    COPYFILE_DISABLE=1 tar --null --no-recursion -T - -cf -
"""
RECEIVE_SCRIPT = 'mkdir -p "$1" && tar -C "$1" -xf -'


class MoveFailed(Exception):
    pass


@dataclass(frozen=True)
class Place:
    host: str | None
    home: str
    user_identifier: str
    system: str

    def command(self, script: str, *arguments: str) -> list[str]:
        words = ["bash", "-c", script, "agent-session", *arguments]
        if self.host is None:
            return words
        return [*SSH_COMMAND, self.host, REMOTE_PATH_SCRIPT + shlex.join(words)]

    def run(self, script: str, *arguments: str, check: bool = True) -> str:
        completed = subprocess.run(
            self.command(script, *arguments),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=False,
        )
        if check and completed.returncode != 0:
            raise MoveFailed(
                completed.stderr.strip()
                or f"a command on {self.host or 'this machine'} "
                f"exited with status {completed.returncode}"
            )
        return completed.stdout

    def expand(self, path: str) -> str:
        if path == "~" or path.startswith("~/"):
            return self.home + path[1:]
        return path

    def temporary_directory(self) -> str:
        return (
            f"{TEMPORARY_DIRECTORY_BY_SYSTEM[self.system]}"
            f"/claude-{self.user_identifier}"
        )

    def git_address(self, path: str) -> str:
        return path if self.host is None else f"{self.host}:{path}"

    def send(self, source: str, names: list[str], destination: str) -> str:
        with tempfile.TemporaryFile("w+") as complaints_file:
            sender = subprocess.Popen(
                ["bash", "-c", SEND_SCRIPT, "agent-session", source, *names],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=complaints_file,
            )
            receiver = subprocess.run(
                self.command(RECEIVE_SCRIPT, destination),
                stdin=sender.stdout,
                capture_output=True,
                text=True,
                check=False,
            )
            sender.stdout.close()
            sender.wait()
            complaints_file.seek(0)
            complaints = complaints_file.read().strip()
        if receiver.returncode != 0:
            raise MoveFailed(f"copying {source} failed: {receiver.stderr.strip()}")
        if sender.returncode != 0:
            return complaints or f"reading {source} failed"
        return ""


def this_place() -> Place:
    return Place(None, str(Path.home()), str(os.getuid()), platform.system())


def place_on(host: str) -> Place:
    unprobed = Place(host, "", "", "")
    facts = unprobed.run('printf "%s\\n" "$HOME" "$(id -u)" "$(uname -s)"').split("\n")
    return Place(host, facts[0], facts[1], facts[2])


def known_hosts() -> dict[str, str]:
    completed = subprocess.run(
        ["rex", "--autostart=false", "hosts", "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        raise MoveFailed(f"rex hosts failed: {completed.stderr.strip()}")
    hosts = {}
    for entry in json.loads(completed.stdout).get("hosts", []):
        host = entry["host"]
        for endpoint in host.get("endpoints", []):
            if endpoint.startswith("ssh://"):
                hosts[host["label"]] = endpoint.removeprefix("ssh://")
                break
    return hosts


def this_machine_name() -> str:
    try:
        identity = Path.home() / "clawde" / "host-identity.json"
        return json.loads(identity.read_text())["alias"]
    except (OSError, ValueError, KeyError):
        return re.sub(r"\..*$", "", platform.node())

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import time
import uuid

from herdr_agent_session_report_handler import (
    non_empty_string_or_none,
    reportable_agent_session_identifier,
)
from herdr_pane_client import belongs_to_a_subagent


def resume_environment() -> tuple[str, str] | None:
    block = os.environ.get("REX_BLOCK")
    token = os.environ.get("CODEX_REX_RESUME_CREDENTIAL")
    if block and token:
        return block, token
    return None


def hook_session_identifier(hook_input: dict) -> str | None:
    if belongs_to_a_subagent(hook_input):
        return None
    identifier = reportable_agent_session_identifier(
        hook_input, "codex", non_empty_string_or_none(hook_input.get("transcript_path"))
    )
    if identifier is not None and str(uuid.UUID(identifier)) == identifier:
        return identifier
    return None


def handle(hook_input: dict) -> None:
    if os.environ.get("CODEX_REX_AUTORESTORE") != "1":
        return
    environment = resume_environment()
    if environment is None:
        return
    try:
        identifier = hook_session_identifier(hook_input)
        if identifier is not None:
            report_resume(*environment, identifier)
    except (OSError, ValueError, subprocess.SubprocessError):
        return


def foreground_codex_pid(block: str) -> int | None:
    state = subprocess.check_output(
        [
            "rex",
            "--autostart=false",
            "--timeout=1s",
            "block",
            "call",
            "-b",
            block,
            "process",
        ],
        stderr=subprocess.DEVNULL,
        timeout=1.5,
    )
    foreground = json.loads(state).get("foreground") or {}
    if foreground.get("name") != "codex":
        return None
    pid = foreground.get("pid")
    if isinstance(pid, int) and pid > 0:
        return pid
    return None


def process_terminal(pid: int) -> str | None:
    terminal = subprocess.check_output(
        ["ps", "-p", str(pid), "-o", "tty="],
        stderr=subprocess.DEVNULL,
        text=True,
        timeout=0.5,
    ).strip()
    if re.fullmatch(r"ttys[0-9a-z]+|pts/[0-9]+", terminal):
        return f"/dev/{terminal}"
    return None


def resume_message(pid: int, token: str, identifier: str) -> bytes:
    arguments = ",".join(
        base64.b64encode(argument.encode()).decode()
        for argument in ("codex", "resume", identifier)
    )
    body = f"pid={pid}:time={int(time.time())}:argv={arguments}"
    digest = hashlib.sha256(f"{body}:{token}".encode()).hexdigest()
    return f"\x1b]7577;{body}:mac={digest}\x1b\\".encode()


def write_to_owned_terminal(terminal: str, message: bytes) -> bool:
    descriptor = os.open(
        terminal, os.O_WRONLY | os.O_NOCTTY | os.O_NONBLOCK | os.O_NOFOLLOW
    )
    try:
        device = os.fstat(descriptor)
        if stat.S_ISCHR(device.st_mode) and device.st_uid == os.geteuid():
            return os.write(descriptor, message) == len(message)
        return False
    finally:
        os.close(descriptor)


def report_resume(
    block: str, token: str, identifier: str, expected_pid: int | None = None
) -> bool:
    pid = foreground_codex_pid(block)
    if pid is None:
        return False
    if expected_pid is not None and pid != expected_pid:
        return False
    terminal = process_terminal(pid)
    if terminal is None:
        return False
    return write_to_owned_terminal(terminal, resume_message(pid, token, identifier))


def report_on_launch(process_id: int, identifier: str) -> None:
    environment = resume_environment()
    if environment is None or str(uuid.UUID(identifier)) != identifier:
        return
    for delay in (0, 0.05, 0.15, 0.4):
        time.sleep(delay)
        os.kill(process_id, 0)
        if report_resume(*environment, identifier, expected_pid=process_id):
            return


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["--session-start"]:
            handle(json.load(sys.stdin))
        else:
            report_on_launch(int(sys.argv[1]), sys.argv[2])
    except (IndexError, OSError, ValueError, subprocess.SubprocessError):
        pass

from __future__ import annotations

import os
import socket
import sys

from git_program import git_program
from hook_state_directory import hook_state_directory

SOCKET_NAME = "fsmonitor--daemon.ipc"
LONGEST_SOCKET_PATH = 103
ANSWER_TIMEOUT_SECONDS = 2
UNKNOWN_TOKEN = "builtin:unknown:0"
EVERYTHING_CHANGED = "/"
MONITOR_FOLLOWS_FOLDERS = sys.platform == "darwin"
END_OF_MESSAGE = b"0000"
INHERITED_VARIABLES = ("HOME", "PATH", "USER", "LOGNAME", "TMPDIR")


def ask_for_changes(git_directory: str, token: str | None) -> socket.socket | None:
    connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    connection.settimeout(ANSWER_TIMEOUT_SECONDS)
    question = (token or UNKNOWN_TOKEN).encode()
    try:
        _connect(connection, git_directory)
        connection.sendall(b"%04x" % (len(question) + 4) + question + END_OF_MESSAGE)
    except OSError:
        connection.close()
        return None
    return connection


def read_changes(connection: socket.socket) -> tuple[str, list[str]] | None:
    try:
        with connection, connection.makefile("rb") as stream:
            answer = b"".join(_packets(stream))
    except (OSError, ValueError):
        return None
    token, *paths = answer.decode("utf-8", "surrogateescape").split("\0")
    if not token.startswith("builtin:"):
        return None
    return token, [path for path in paths if path]


def _packets(stream):
    while True:
        header = stream.read(4)
        if header == END_OF_MESSAGE:
            return
        length = int(header, 16) - 4
        packet = stream.read(length)
        if length <= 0 or len(packet) != length:
            raise ValueError("the file monitor's answer was cut short")
        yield packet


def lost_a_folder(working_tree: str, changed_paths: list[str]) -> bool:
    return not MONITOR_FOLLOWS_FOLDERS and any(
        os.path.isdir(os.path.join(working_tree, path))
        for path in changed_paths
        if path != EVERYTHING_CHANGED
    )


def restart_monitor(working_tree: str) -> None:
    _run_monitor_command(working_tree, "stop").wait()
    start_monitor(working_tree)


def start_monitor(working_tree: str) -> None:
    _run_monitor_command(working_tree, "start")


def _run_monitor_command(working_tree: str, command: str) -> subprocess.Popen:
    import subprocess

    environment = {
        name: os.environ[name] for name in INHERITED_VARIABLES if name in os.environ
    }
    return subprocess.Popen(
        [git_program(), "-C", working_tree, "fsmonitor--daemon", command],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
        env=environment,
    )


def _connect(connection: socket.socket, git_directory: str) -> None:
    socket_path = os.path.join(git_directory, SOCKET_NAME)
    if len(os.fsencode(socket_path)) <= LONGEST_SOCKET_PATH:
        connection.connect(socket_path)
        return
    if not os.path.exists(socket_path):
        raise FileNotFoundError(socket_path)
    short_directory = os.path.join(
        hook_state_directory(), f"m{os.getpid()}-{connection.fileno()}"
    )
    os.symlink(git_directory, short_directory)
    try:
        connection.connect(os.path.join(short_directory, SOCKET_NAME))
    finally:
        os.unlink(short_directory)

from __future__ import annotations

import os
import socket
import sys

from git_program import git_program

SOCKET_NAME = "fsmonitor--daemon.ipc"
LONGEST_SOCKET_PATH = 103
ANSWER_TIMEOUT_SECONDS = 2
UNKNOWN_TOKEN = "builtin:unknown:0"
EVERYTHING_CHANGED = "/"
END_OF_MESSAGE = b"0000"
INHERITED_VARIABLES = ("HOME", "PATH", "USER", "LOGNAME", "TMPDIR")


def can_monitor(git_directory: str) -> bool:
    return (
        sys.platform == "darwin"
        and len(os.fsencode(_socket_path(git_directory))) <= LONGEST_SOCKET_PATH
    )


def ask_for_changes(git_directory: str, token: str | None) -> socket.socket | None:
    connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    connection.settimeout(ANSWER_TIMEOUT_SECONDS)
    question = (token or UNKNOWN_TOKEN).encode()
    try:
        connection.connect(_socket_path(git_directory))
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


def start_monitor(working_tree: str) -> None:
    import subprocess

    environment = {
        name: os.environ[name] for name in INHERITED_VARIABLES if name in os.environ
    }
    subprocess.Popen(
        [git_program(), "-C", working_tree, "fsmonitor--daemon", "start"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
        env=environment,
    )


def _socket_path(git_directory: str) -> str:
    return os.path.join(git_directory, SOCKET_NAME)

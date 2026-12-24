from __future__ import annotations

import json
import os
import signal
import socket
import subprocess
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

PROXY_HOST = "127.0.0.1"
PICTURE_CONTEXT_MODEL = "claude-opus-5-6"
PROXY_GPT_PROFILES = {
    PICTURE_CONTEXT_MODEL: {
        "stripCols": 260,
        "style": {"cellWBonus": 1, "cellHBonus": 4},
        "historyStyle": {},
    }
}
LISTEN_POLL_INTERVAL_SECONDS = 0.1
PROBE_CONNECTION_TIMEOUT_SECONDS = 0.5
PROXY_STOP_GRACE_SECONDS = 5.0


class ProxyStartupError(Exception):
    pass


def free_loopback_port() -> int:
    with socket.socket() as probe:
        probe.bind((PROXY_HOST, 0))
        return probe.getsockname()[1]


def proxy_environment(launch_directory: Path, port: int) -> dict[str, str]:
    environment = dict(os.environ)
    environment.pop("ANTHROPIC_BASE_URL", None)
    environment.pop("ANTHROPIC_UPSTREAM", None)
    environment.update(
        {
            "PORT": str(port),
            "HOST": PROXY_HOST,
            "PXPIPE_MODELS": PICTURE_CONTEXT_MODEL,
            "PXPIPE_SESSION_STATE": "off",
            "PXPIPE_LOG": str(launch_directory / "events.jsonl"),
            "PXPIPE_CONFIG": str(launch_directory / "config.json"),
            "PXPIPE_GPT_PROFILES": json.dumps(PROXY_GPT_PROFILES),
        }
    )
    return environment


def port_accepts_connections(port: int) -> bool:
    try:
        with socket.create_connection(
            (PROXY_HOST, port), PROBE_CONNECTION_TIMEOUT_SECONDS
        ):
            return True
    except OSError:
        return False


def wait_until_proxy_listens(
    process: subprocess.Popen[bytes],
    port: int,
    timeout_seconds: float,
    log_path: Path,
) -> None:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        exit_code = process.poll()
        if exit_code is not None:
            raise ProxyStartupError(
                f"the pxpipe proxy exited with code {exit_code} before accepting "
                f"connections; see {log_path}"
            )
        if port_accepts_connections(port):
            return
        time.sleep(LISTEN_POLL_INTERVAL_SECONDS)
    raise ProxyStartupError(
        f"the pxpipe proxy did not accept connections on {PROXY_HOST}:{port} "
        f"within {timeout_seconds:g} seconds; see {log_path}"
    )


def signal_proxy_group(process: subprocess.Popen[bytes], sent_signal: int) -> None:
    try:
        os.killpg(process.pid, sent_signal)
    except ProcessLookupError:
        pass


def stop_proxy(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is not None:
        return
    signal_proxy_group(process, signal.SIGTERM)
    try:
        process.wait(timeout=PROXY_STOP_GRACE_SECONDS)
    except subprocess.TimeoutExpired:
        signal_proxy_group(process, signal.SIGKILL)
        process.wait()


@contextmanager
def running_proxy(
    proxy_binary: str,
    launch_directory: Path,
    port: int,
    startup_timeout_seconds: float,
) -> Iterator[None]:
    log_path = launch_directory / "server.log"
    with log_path.open("ab") as log_file:
        process = subprocess.Popen(
            [proxy_binary],
            env=proxy_environment(launch_directory, port),
            stdin=subprocess.DEVNULL,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    try:
        wait_until_proxy_listens(process, port, startup_timeout_seconds, log_path)
        yield
    finally:
        stop_proxy(process)

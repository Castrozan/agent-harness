from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path

SCRIPTS_DIRECTORY = Path(__file__).resolve().parents[2] / "scripts"
LAUNCHER_PATH = SCRIPTS_DIRECTORY / "claude_pxpipe.py"

LISTENING_PROXY_SOURCE = """
import json, os, socket
from pathlib import Path

records = Path(os.environ["FAKE_RECORD_DIRECTORY"])
(records / "proxy.pid").write_text(str(os.getpid()))
(records / "proxy-environment.json").write_text(json.dumps(dict(os.environ)))
server = socket.socket()
server.bind((os.environ["HOST"], int(os.environ["PORT"])))
server.listen(8)
while True:
    server.accept()[0].close()
"""

SILENT_PROXY_SOURCE = """
import os, time
from pathlib import Path

Path(os.environ["FAKE_RECORD_DIRECTORY"], "proxy.pid").write_text(str(os.getpid()))
time.sleep(120)
"""

FAILING_PROXY_SOURCE = """
import sys

sys.exit(3)
"""

CLAUDE_SOURCE = """
import json, os, socket, sys, time
from pathlib import Path

records = Path(os.environ["FAKE_RECORD_DIRECTORY"])
base_url = os.environ["ANTHROPIC_BASE_URL"]
host, port = base_url.removeprefix("http://").split(":")
try:
    socket.create_connection((host, int(port)), 2).close()
    proxy_reachable = True
except OSError:
    proxy_reachable = False
pending = records / "claude.json.pending"
pending.write_text(json.dumps({
    "arguments": sys.argv[1:],
    "base_url": base_url,
    "proxy_reachable": proxy_reachable,
}))
os.replace(pending, records / "claude.json")
release_file = os.environ.get("FAKE_CLAUDE_RELEASE_FILE")
if release_file:
    deadline = time.monotonic() + 30
    while not Path(release_file).exists() and time.monotonic() < deadline:
        time.sleep(0.05)
sys.exit(int(os.environ.get("FAKE_CLAUDE_EXIT_CODE", "0")))
"""


def write_executable(path: Path, source: str) -> Path:
    path.write_text(f"#!{sys.executable}\n{source}")
    path.chmod(0o755)
    return path


def records_directory(tmp_path: Path) -> Path:
    return tmp_path / "records"


def state_root(tmp_path: Path) -> Path:
    return tmp_path / "state" / "claude-pxpipe"


def launcher_environment(
    tmp_path: Path, proxy_source: str = LISTENING_PROXY_SOURCE, **overrides: str
) -> dict[str, str]:
    executables = tmp_path / "executables"
    executables.mkdir(exist_ok=True)
    records_directory(tmp_path).mkdir(exist_ok=True)
    environment = {
        name: value
        for name, value in os.environ.items()
        if not name.startswith("ANTHROPIC_")
    }
    environment.update(
        CLAUDE_PXPIPE_PROXY_BINARY=str(
            write_executable(executables / "pxpipe", proxy_source)
        ),
        CLAUDE_PXPIPE_CLAUDE_BINARY=str(
            write_executable(executables / "claude", CLAUDE_SOURCE)
        ),
        CLAUDE_PXPIPE_PROXY_STARTUP_TIMEOUT_SECONDS="20",
        XDG_STATE_HOME=str(tmp_path / "state"),
        FAKE_RECORD_DIRECTORY=str(records_directory(tmp_path)),
    )
    environment.update(overrides)
    return environment


def run_launcher(
    environment: dict[str, str], arguments: Sequence[str] = ()
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(LAUNCHER_PATH), *arguments],
        env=environment,
        capture_output=True,
        text=True,
        timeout=60,
    )


def start_launcher(
    environment: dict[str, str], arguments: Sequence[str] = ()
) -> subprocess.Popen[bytes]:
    return subprocess.Popen(
        [sys.executable, str(LAUNCHER_PATH), *arguments],
        env=environment,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def claude_record(tmp_path: Path) -> dict[str, object]:
    return json.loads((records_directory(tmp_path) / "claude.json").read_text())


def proxy_environment_record(tmp_path: Path) -> dict[str, str]:
    return json.loads(
        (records_directory(tmp_path) / "proxy-environment.json").read_text()
    )


def proxy_process_id(tmp_path: Path) -> int:
    return int((records_directory(tmp_path) / "proxy.pid").read_text())


def process_is_alive(process_id: int) -> bool:
    try:
        os.kill(process_id, 0)
    except ProcessLookupError:
        return False
    return True


def wait_until(condition: Callable[[], bool], timeout_seconds: float = 20.0) -> None:
    deadline = time.monotonic() + timeout_seconds
    while not condition():
        assert time.monotonic() < deadline, "condition not met in time"
        time.sleep(0.05)

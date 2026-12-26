import json
import os
import shutil
import signal
import subprocess
import time
from pathlib import Path

RESPONSE_TIMEOUT_SECONDS = 30
COLLECTION_GRACE_SECONDS = 300


def session_directory(window_id):
    cache = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
    return cache / "window-recording" / str(window_id)


def recorder_is_running(session):
    try:
        process_id = int((session / "pid").read_text())
    except (FileNotFoundError, ValueError):
        return False
    try:
        os.waitpid(process_id, os.WNOHANG)
    except ChildProcessError:
        pass
    try:
        os.kill(process_id, 0)
    except ProcessLookupError:
        return False
    return True


def require_running(session):
    if not recorder_is_running(session):
        errors = (session / "errors").read_text().strip()
        raise SystemExit(errors or "the recorder is not running")


def send_request(session, tool, arguments):
    request_id = str(time.time_ns())
    request = {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": "tools/call",
        "params": {"name": tool, "arguments": arguments},
    }
    requests = os.open(session / "requests", os.O_RDWR | os.O_NONBLOCK)
    os.write(requests, json.dumps(request).encode() + b"\n")
    return request_id, requests


def find_response(session, request_id):
    lines = (session / "responses").read_text().splitlines(keepends=True)
    responses = [json.loads(line) for line in lines if line.endswith("\n")]
    return next((each for each in responses if each["id"] == request_id), None)


def read_answer(response):
    if "error" in response:
        raise SystemExit(response["error"]["message"])
    answer = response["result"]["structuredContent"]
    if "error" in answer:
        raise SystemExit(answer["error"])
    return answer


def call_recorder(session, tool, arguments):
    request_id, requests = send_request(session, tool, arguments)
    deadline = time.monotonic() + RESPONSE_TIMEOUT_SECONDS
    try:
        while time.monotonic() < deadline:
            response = find_response(session, request_id)
            if response:
                return read_answer(response)
            require_running(session)
            time.sleep(0.02)
    finally:
        os.close(requests)
    raise SystemExit(f"{tool} got no answer in {RESPONSE_TIMEOUT_SECONDS} seconds")


def launch_recorder(session, output_directory, duration):
    os.mkfifo(session / "requests", 0o600)
    requests = os.open(session / "requests", os.O_RDWR)
    with (
        (session / "responses").open("w") as responses,
        (session / "errors").open("w") as errors,
    ):
        recorder = subprocess.Popen(
            [
                "timeout",
                str(duration + COLLECTION_GRACE_SECONDS),
                "clot",
                "mcp",
                "--allow-window",
                session.name,
                "--output-dir",
                str(output_directory),
            ],
            stdin=requests,
            stdout=responses,
            stderr=errors,
            start_new_session=True,
        )
    os.close(requests)
    (session / "pid").write_text(str(recorder.pid))


def end_recorder(session):
    if recorder_is_running(session):
        os.kill(int((session / "pid").read_text()), signal.SIGTERM)
    shutil.rmtree(session)

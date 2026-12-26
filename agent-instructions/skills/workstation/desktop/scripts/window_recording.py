import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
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


def recorder_errors(session):
    errors = (session / "errors").read_text().strip()
    return errors or "the recorder is not running"


def recorder_answer(response):
    if "error" in response:
        raise SystemExit(response["error"]["message"])
    answer = response["result"]["structuredContent"]
    if "error" in answer:
        raise SystemExit(answer["error"])
    return answer


def call_recorder(session, tool, arguments):
    request_id = str(time.time_ns())
    request = {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": "tools/call",
        "params": {"name": tool, "arguments": arguments},
    }
    requests = os.open(session / "requests", os.O_RDWR)
    try:
        os.write(requests, json.dumps(request).encode() + b"\n")
        deadline = time.monotonic() + RESPONSE_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            for line in (session / "responses").read_text().splitlines(keepends=True):
                if not line.endswith("\n"):
                    continue
                response = json.loads(line)
                if response["id"] == request_id:
                    return recorder_answer(response)
            if not recorder_is_running(session):
                raise SystemExit(recorder_errors(session))
            time.sleep(0.02)
    finally:
        os.close(requests)
    raise SystemExit(f"{tool} got no answer in {RESPONSE_TIMEOUT_SECONDS} seconds")


def end_recorder(session):
    if recorder_is_running(session):
        os.kill(int((session / "pid").read_text()), signal.SIGTERM)
    shutil.rmtree(session)


def launch_recorder(session, window_id, output_directory, duration):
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
                str(window_id),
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


def active_session(window_id):
    session = session_directory(window_id)
    if not recorder_is_running(session):
        raise SystemExit(f"window {window_id} has no recording")
    return session


def list_windows(_options):
    listing = subprocess.run(
        ["clot", "windows", "--json"], capture_output=True, text=True
    )
    if not listing.stdout:
        raise SystemExit(listing.stderr.strip())
    answer = json.loads(listing.stdout)
    if "error" in answer:
        raise SystemExit(answer["error"])
    return answer


def start(options):
    session = session_directory(options.window)
    if recorder_is_running(session):
        raise SystemExit(f"window {options.window} already has a recording; stop it")
    if session.exists():
        shutil.rmtree(session)
    session.mkdir(parents=True, mode=0o700)
    output = options.out.expanduser().resolve()
    launch_recorder(session, options.window, output.parent, options.duration)
    arguments = {
        "window_id": options.window,
        "out": output.name,
        "duration": options.duration,
        "fps": options.fps,
    }
    if options.blur:
        arguments["blur"] = options.blur
    try:
        return call_recorder(session, "start_recording", arguments)
    except SystemExit:
        end_recorder(session)
        raise


def cue(options):
    tool = {"move": "move_cursor", "click": "click_cue"}[options.command]
    session = active_session(options.window)
    return call_recorder(session, tool, {"x": options.x, "y": options.y})


def stop(options):
    session = active_session(options.window)
    try:
        return call_recorder(session, "stop_recording", {})
    finally:
        end_recorder(session)


def blur_region(text):
    x, y, width, height = map(float, text.split(","))
    return {"x": x, "y": y, "w": width, "h": height}


def parse_options():
    parser = argparse.ArgumentParser(
        prog="window-recording",
        description="Record one Mac window to MP4 without touching the pointer.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    windows_command = commands.add_parser("windows", help="list windows and their IDs")
    windows_command.set_defaults(run=list_windows)

    start_command = commands.add_parser("start", help="record until stop or duration")
    start_command.add_argument("--window", type=int, required=True)
    start_command.add_argument("--out", type=Path, required=True)
    start_command.add_argument(
        "--duration", type=float, default=120, help="seconds, at most 600"
    )
    start_command.add_argument("--fps", type=int, default=60)
    start_command.add_argument(
        "--blur",
        type=blur_region,
        action="append",
        metavar="X,Y,WIDTH,HEIGHT",
        help="fractions of the window; repeat for more regions",
    )
    start_command.set_defaults(run=start)

    for name, description in (
        ("move", "move the drawn pointer"),
        ("click", "draw a click and zoom to it"),
    ):
        cue_command = commands.add_parser(name, help=description)
        cue_command.add_argument("--window", type=int, required=True)
        cue_command.add_argument("x", type=float, help="0 left to 1 right")
        cue_command.add_argument("y", type=float, help="0 top to 1 bottom")
        cue_command.set_defaults(run=cue)

    stop_command = commands.add_parser("stop", help="save the MP4 and print its path")
    stop_command.add_argument("--window", type=int, required=True)
    stop_command.set_defaults(run=stop)
    return parser.parse_args()


if __name__ == "__main__":
    selected = parse_options()
    json.dump(selected.run(selected), sys.stdout, indent=2)
    print()

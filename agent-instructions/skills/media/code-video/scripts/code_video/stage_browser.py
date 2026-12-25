import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

from stage_requests import request_handler

STAGE_DIRECTORY = Path(__file__).resolve().parent.parent / "stage"
STALL_SECONDS = 180


class StageError(Exception):
    pass


class StageSession:
    def __init__(self, project, request, choose_frames, open_sink, score_path=None):
        self.request = request
        self.choose_frames = choose_frames
        self.open_sink = open_sink
        self.score_path = score_path
        self.roots = {
            "project": Path(project).resolve(),
            "stage": STAGE_DIRECTORY,
            "three": Path(os.environ["CODE_VIDEO_THREE"]),
            "fonts": Path(os.environ["CODE_VIDEO_FONTS"]),
        }
        self.plan = None
        self.sink = None
        self.expected = 0
        self.received = 0
        self.failure = None
        self.ended = threading.Event()
        self.last_activity = time.monotonic()

    def fail(self, reason):
        self.failure = self.failure or reason
        self.ended.set()

    def resolve(self, path):
        root_name, _, remainder = path.lstrip("/").partition("/")
        root = self.roots.get(root_name)
        if root is None:
            return None
        resolved = (root / remainder).resolve()
        inside = resolved.is_relative_to(root.resolve())
        return resolved if inside and resolved.is_file() else None

    def accept(self, path, body):
        self.last_activity = time.monotonic()
        receive = {
            "/plan": self.receive_plan,
            "/score": self.receive_score,
            "/frame": self.receive_frame,
            "/failure": self.receive_failure,
            "/finished": self.receive_end,
        }.get(path)
        return (receive(body) if receive else None) or b""

    def receive_plan(self, body):
        self.plan = json.loads(body)
        frames = self.choose_frames(self.plan)
        self.expected = len(frames)
        if frames:
            self.sink = self.open_sink(self.plan)
        print(f"{self.plan['graphicsName']}: {len(frames)} frames", file=sys.stderr)
        return json.dumps(frames).encode()

    def receive_score(self, body):
        self.score_path.write_bytes(body)

    def receive_frame(self, body):
        self.sink.stdin.write(body)
        self.received += 1
        if self.received % 60 == 0:
            print(f"{self.received}/{self.expected} frames", file=sys.stderr)

    def receive_failure(self, body):
        self.fail(body.decode(errors="replace"))

    def receive_end(self, body):
        self.ended.set()


def chrome_command(address, profile):
    graphics = "metal" if sys.platform == "darwin" else "gl-egl"
    return [
        os.environ["CODE_VIDEO_CHROME"],
        "--headless=new",
        f"--use-angle={graphics}",
        "--ignore-gpu-blocklist",
        "--disable-background-timer-throttling",
        "--disable-renderer-backgrounding",
        "--disable-background-networking",
        "--force-color-profile=srgb",
        "--no-first-run",
        "--no-default-browser-check",
        "--use-mock-keychain",
        f"--user-data-dir={profile}",
        address,
    ]


def stop_process(process):
    process.terminate()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def wait_for_end(session, chrome):
    while not session.ended.wait(timeout=1):
        if chrome.poll() is not None:
            session.fail(f"Chrome exited with status {chrome.returncode}")
        elif time.monotonic() - session.last_activity > STALL_SECONDS:
            session.fail(f"The film sent nothing for {STALL_SECONDS} seconds")


def close_sink(session):
    if session.sink is None:
        return
    session.sink.stdin.close()
    if session.sink.wait() != 0:
        session.fail("ffmpeg could not encode the frames")


def play(session):
    server = ThreadingHTTPServer(("127.0.0.1", 0), request_handler(session))
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory(
        prefix="code-video-chrome-", ignore_cleanup_errors=True
    ) as profile:
        chrome = subprocess.Popen(
            chrome_command(f"http://127.0.0.1:{server.server_port}/", profile),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            wait_for_end(session, chrome)
        finally:
            stop_process(chrome)
            server.shutdown()
            close_sink(session)
    if session.failure:
        raise StageError(session.failure)
    if session.received != session.expected:
        raise StageError(f"Received {session.received} of {session.expected} frames")
    return session.plan

import json
import mimetypes
import os
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

STAGE_DIRECTORY = Path(__file__).resolve().parent.parent / "stage"
STALL_SECONDS = 180
PAGE = """<!doctype html><meta charset="utf-8">
<script type="importmap">{"imports":{
"three":"/three/build/three.module.js",
"three/addons/":"/three/examples/jsm/",
"code-video/kit":"/stage/kit.js",
"code-video/mixer":"/stage/mixer.js",
"code-video/instruments":"/stage/instruments.js"}}</script>
<script type="module" src="/stage/main.js"></script>"""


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
        if path == "/plan":
            self.plan = json.loads(body)
            frames = self.choose_frames(self.plan)
            self.expected = len(frames)
            if frames:
                self.sink = self.open_sink(self.plan)
            print(f"{self.plan['graphicsName']}: {len(frames)} frames", file=sys.stderr)
            return json.dumps(frames).encode()
        if path == "/score":
            self.score_path.write_bytes(body)
        elif path == "/frame":
            self.sink.stdin.write(body)
            self.received += 1
            if self.received % 60 == 0:
                print(f"{self.received}/{self.expected} frames", file=sys.stderr)
        elif path == "/failure":
            self.fail(body.decode(errors="replace"))
        elif path == "/finished":
            self.ended.set()
        return b""


def request_handler(session):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def answer(self, status, body=b"", content_type="application/octet-stream"):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = unquote(urlsplit(self.path).path)
            if path == "/":
                return self.answer(200, PAGE.encode(), "text/html")
            if path == "/request":
                return self.answer(200, json.dumps(session.request).encode())
            if path == "/favicon.ico":
                return self.answer(204)
            file = session.resolve(path)
            if file is None:
                session.fail(f"The film asked for a missing file: {path}")
                return self.answer(404)
            content_type = (
                "text/javascript"
                if file.suffix in {".js", ".mjs"}
                else mimetypes.guess_type(file.name)[0]
            )
            return self.answer(
                200, file.read_bytes(), content_type or "application/octet-stream"
            )

        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            try:
                self.answer(200, session.accept(urlsplit(self.path).path, body))
            except Exception as error:
                session.fail(f"{type(error).__name__}: {error}")
                self.answer(500)

        def log_message(self, *arguments):
            return

    return Handler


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

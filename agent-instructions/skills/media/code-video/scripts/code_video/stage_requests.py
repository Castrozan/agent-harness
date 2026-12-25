import json
import mimetypes
from http.server import BaseHTTPRequestHandler
from urllib.parse import unquote, urlsplit

PAGE = """<!doctype html><meta charset="utf-8">
<script type="importmap">{"imports":{
"three":"/three/build/three.module.js",
"three/addons/":"/three/examples/jsm/",
"code-video/kit":"/stage/kit.js",
"code-video/mixer":"/stage/mixer.js",
"code-video/instruments":"/stage/instruments.js"}}</script>
<script type="module" src="/stage/main.js"></script>"""


def content_type_of(file):
    if file.suffix in {".js", ".mjs"}:
        return "text/javascript"
    return mimetypes.guess_type(file.name)[0] or "application/octet-stream"


def fixed_answer(session, path):
    return {
        "/": (200, PAGE.encode(), "text/html"),
        "/request": (200, json.dumps(session.request).encode()),
        "/favicon.ico": (204,),
    }.get(path)


def file_answer(session, path):
    file = session.resolve(path)
    if file is None:
        session.fail(f"The film asked for a missing file: {path}")
        return (404,)
    return (200, file.read_bytes(), content_type_of(file))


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
            self.answer(*(fixed_answer(session, path) or file_answer(session, path)))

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

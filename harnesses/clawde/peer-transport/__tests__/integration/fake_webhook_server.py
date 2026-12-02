import http.server
import json
import threading
import time
from types import SimpleNamespace

from remote_peer_daemon_requests import WEBHOOK_PATH


class QuietThreadingHTTPServer(http.server.ThreadingHTTPServer):
    daemon_threads = True


def serve_in_background(server):
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()

    def shut_down():
        server.shutdown()
        worker.join(timeout=2)
        server.server_close()

    return shut_down


def serve_fake_webhook():
    state = SimpleNamespace(
        status_code=204,
        redirect_location=None,
        stalled_body_seconds=0,
        on_delivery=None,
        deliveries=[],
    )

    class FakeWebhookHandler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            payload = json.loads(body)
            state.deliveries.append(
                SimpleNamespace(
                    path=self.path, headers=dict(self.headers), payload=payload
                )
            )
            if state.on_delivery is not None:
                state.on_delivery(payload)
            self.send_response(state.status_code)
            if state.redirect_location:
                self.send_header("Location", state.redirect_location)
            if state.stalled_body_seconds:
                self.send_header("Content-Length", "1024")
                self.end_headers()
                self.wfile.write(b"{")
                self.wfile.flush()
                time.sleep(state.stalled_body_seconds)
                return
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, format, *args):
            return

    server = QuietThreadingHTTPServer(("127.0.0.1", 0), FakeWebhookHandler)
    state.url = f"http://127.0.0.1:{server.server_address[1]}{WEBHOOK_PATH}"
    return state, serve_in_background(server)

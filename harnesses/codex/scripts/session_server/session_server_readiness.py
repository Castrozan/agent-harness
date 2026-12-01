from pathlib import Path
import socket
import time


class SessionServerReadinessTimeout(TimeoutError):
    pass


def wait_for_session_server(server, socket_path: Path) -> None:
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline:
        if server.poll() is not None:
            raise RuntimeError("Codex private session server exited during startup")
        if socket_path.is_socket():
            try:
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
                    connection.settimeout(
                        min(0.25, max(0.0, deadline - time.monotonic()))
                    )
                    connection.connect(str(socket_path))
                    return
            except OSError:
                pass
        time.sleep(0.05)
    raise SessionServerReadinessTimeout(
        "Codex private session server did not become ready within 5s"
    )

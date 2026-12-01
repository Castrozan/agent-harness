from contextlib import suppress
import os
import syslog
from typing import NoReturn


def exec_native_codex_after_readiness_timeout(
    binary: str, arguments: list[str]
) -> NoReturn:
    with suppress(OSError):
        syslog.openlog("codex-private-session")
        syslog.syslog(
            syslog.LOG_ERR,
            "private_server_readiness_timeout: Codex private session server did not become ready within 5s",
        )
    environment = os.environ.copy()
    environment.pop("CODEX_SESSION_SOCKET_PATH", None)
    environment.pop("CODEX_THREAD_ID", None)
    os.execve(binary, [binary, "--no-daemon", *arguments], environment)

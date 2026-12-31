from __future__ import annotations

import os
import select
import time

STANDARD_INPUT, STANDARD_OUTPUT, STANDARD_ERROR = range(3)
BROKEN_PIPE_SIGNAL = 13
KILL_SIGNAL = 9
READ_BYTES = 65536


class DirectProgram:
    def __init__(
        self, arguments: list[str], request: str = "", keeps_errors: bool = False
    ):
        self.arguments = arguments
        request_reader, request_writer = os.pipe()
        output_reader, output_writer = os.pipe()
        error_reader, error_writer = os.pipe() if keeps_errors else (None, None)
        error_action = (
            (os.POSIX_SPAWN_DUP2, error_writer, STANDARD_ERROR)
            if keeps_errors
            else (os.POSIX_SPAWN_OPEN, STANDARD_ERROR, os.devnull, os.O_WRONLY, 0)
        )
        self.readers = [output_reader] + ([error_reader] if keeps_errors else [])
        try:
            self.process_id = os.posix_spawnp(
                arguments[0],
                arguments,
                os.environ,
                file_actions=[
                    (os.POSIX_SPAWN_DUP2, request_reader, STANDARD_INPUT),
                    (os.POSIX_SPAWN_DUP2, output_writer, STANDARD_OUTPUT),
                    error_action,
                ],
                setsigdef=[BROKEN_PIPE_SIGNAL],
            )
        except OSError:
            for descriptor in (request_writer, *self.readers):
                os.close(descriptor)
            raise
        finally:
            for descriptor in (request_reader, output_writer, error_writer):
                if descriptor is not None:
                    os.close(descriptor)
        _send(request_writer, request)

    def finish(self, timeout: float | None = None) -> tuple[int, str, str]:
        deadline = None if timeout is None else time.monotonic() + timeout
        contents = {reader: [] for reader in self.readers}
        open_readers = list(self.readers)
        try:
            while open_readers:
                remaining = (
                    None if deadline is None else max(0, deadline - time.monotonic())
                )
                ready, _, _ = select.select(open_readers, [], [], remaining)
                if not ready:
                    os.kill(self.process_id, KILL_SIGNAL)
                    os.waitpid(self.process_id, 0)
                    raise TimeoutError(f"{self.arguments[0]} did not answer in time")
                for reader in ready:
                    received = os.read(reader, READ_BYTES)
                    if received:
                        contents[reader].append(received)
                    else:
                        open_readers.remove(reader)
        finally:
            for reader in self.readers:
                os.close(reader)
        _, wait_status = os.waitpid(self.process_id, 0)
        output, errors = (
            [_decoded(contents[reader]) for reader in self.readers] + [""]
        )[:2]
        return os.waitstatus_to_exitcode(wait_status), output, errors


def _send(request_writer: int, request: str) -> None:
    try:
        with open(request_writer, "wb") as request_stream:
            request_stream.write(request.encode("utf-8", errors="replace"))
    except BrokenPipeError:
        pass


def _decoded(received: list[bytes]) -> str:
    return b"".join(received).decode("utf-8", errors="replace")

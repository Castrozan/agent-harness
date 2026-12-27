import io
import os
import select

FLEET_KERNEL_COMMAND = "fleet-kernel-unwrapped"
REFUSED_EXIT_STATUS = 1
JUDGING_TIMEOUT_SECONDS = 5
KILL_SIGNAL = 9
STANDARD_INPUT, STANDARD_OUTPUT, STANDARD_ERROR = range(3)


def start_judging(command: str, directory: str, may_destroy: bool):
    restrictions = [] if may_destroy else ["--no-destruction"]
    arguments = [FLEET_KERNEL_COMMAND, "command", directory, *restrictions]
    try:
        kernel, answer_stream = _kernel_judging(arguments, command)
    except OSError:
        return lambda: ""
    return lambda: _broken_law_answered_by(kernel, answer_stream)


def _broken_law_answered_by(kernel: int, answer_stream: io.TextIOWrapper) -> str:
    with answer_stream:
        if not select.select([answer_stream], [], [], JUDGING_TIMEOUT_SECONDS)[0]:
            os.kill(kernel, KILL_SIGNAL)
        answer = answer_stream.read()
    _, wait_status = os.waitpid(kernel, 0)
    if os.waitstatus_to_exitcode(wait_status) != REFUSED_EXIT_STATUS:
        return ""
    return answer.strip()


def _kernel_judging(
    arguments: list[str], request: str
) -> tuple[int, io.TextIOWrapper]:
    request_reader, request_writer = os.pipe()
    answer_reader, answer_writer = os.pipe()
    answer_stream = open(answer_reader, encoding="utf-8", errors="replace")
    with open(request_writer, "wb") as request_stream:
        try:
            kernel = _started_kernel(arguments, request_reader, answer_writer)
        except OSError:
            answer_stream.close()
            raise
        finally:
            os.close(request_reader)
            os.close(answer_writer)
        _send_until_the_kernel_stops_reading(request_stream, request)
    return kernel, answer_stream


def _send_until_the_kernel_stops_reading(
    request_stream: io.BufferedWriter, request: str
) -> None:
    try:
        with request_stream:
            request_stream.write(request.encode("utf-8", errors="replace"))
    except BrokenPipeError:
        pass


def _started_kernel(
    arguments: list[str], request_reader: int, answer_writer: int
) -> int:
    return os.posix_spawnp(
        arguments[0],
        arguments,
        os.environ,
        file_actions=[
            (os.POSIX_SPAWN_DUP2, request_reader, STANDARD_INPUT),
            (os.POSIX_SPAWN_DUP2, answer_writer, STANDARD_OUTPUT),
            (os.POSIX_SPAWN_OPEN, STANDARD_ERROR, os.devnull, os.O_WRONLY, 0),
        ],
    )

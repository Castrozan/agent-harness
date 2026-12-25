import io
import os
import select

FLEET_KERNEL_COMMAND = "fleet-kernel-unwrapped"
REFUSED_EXIT_STATUS = 1
JUDGING_TIMEOUT_SECONDS = 5
KILL_SIGNAL = 9
STANDARD_INPUT, STANDARD_OUTPUT, STANDARD_ERROR = range(3)


def broken_law(command: str, directory: str, may_destroy: bool) -> str:
    restrictions = [] if may_destroy else ["--no-destruction"]
    arguments = [FLEET_KERNEL_COMMAND, "command", directory, *restrictions]
    try:
        exit_status, answer = _judged_without_loading_subprocess(arguments, command)
    except OSError:
        return ""
    return answer.strip() if exit_status == REFUSED_EXIT_STATUS else ""


def _judged_without_loading_subprocess(
    arguments: list[str], request: str
) -> tuple[int, str]:
    request_reader, request_writer = os.pipe()
    answer_reader, answer_writer = os.pipe()
    with (
        open(request_writer, "wb") as request_stream,
        open(answer_reader, encoding="utf-8", errors="replace") as answer_stream,
    ):
        try:
            kernel = _started_kernel(arguments, request_reader, answer_writer)
        finally:
            os.close(request_reader)
            os.close(answer_writer)
        _send_until_the_kernel_stops_reading(request_stream, request)
        if not select.select([answer_stream], [], [], JUDGING_TIMEOUT_SECONDS)[0]:
            os.kill(kernel, KILL_SIGNAL)
        answer = answer_stream.read()
        _, wait_status = os.waitpid(kernel, 0)
    return os.waitstatus_to_exitcode(wait_status), answer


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

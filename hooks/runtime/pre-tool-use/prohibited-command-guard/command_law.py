from direct_program import DirectProgram

FLEET_KERNEL_COMMAND = "fleet-kernel-unwrapped"
REFUSED_EXIT_STATUS = 1
JUDGING_TIMEOUT_SECONDS = 5


def start_judging(command: str, directory: str, may_destroy: bool):
    restrictions = [] if may_destroy else ["--no-destruction"]
    arguments = [FLEET_KERNEL_COMMAND, "command", directory, *restrictions]
    try:
        kernel = DirectProgram(arguments, command)
    except OSError:
        return lambda: ""
    return lambda: _broken_law_answered_by(kernel)


def _broken_law_answered_by(kernel: DirectProgram) -> str:
    try:
        exit_status, answer, _ = kernel.finish(JUDGING_TIMEOUT_SECONDS)
    except TimeoutError:
        return ""
    return answer.strip() if exit_status == REFUSED_EXIT_STATUS else ""

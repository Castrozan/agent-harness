import shutil
import subprocess

FLEET_KERNEL_COMMAND = "fleet-kernel"
REFUSED_EXIT_STATUS = 1
JUDGING_TIMEOUT_SECONDS = 5


def broken_law(command: str, directory: str, may_destroy: bool) -> str:
    fleet_kernel = shutil.which(FLEET_KERNEL_COMMAND)
    if fleet_kernel is None:
        return ""
    restrictions = [] if may_destroy else ["--no-destruction"]
    try:
        judged = subprocess.run(
            [fleet_kernel, "command", directory, *restrictions],
            input=command,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=JUDGING_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return judged.stdout.strip() if judged.returncode == REFUSED_EXIT_STATUS else ""

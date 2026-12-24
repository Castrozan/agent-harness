from __future__ import annotations

import os
import signal
import subprocess
import sys
from collections.abc import Sequence

from pxpipe_proxy.launch_directories import (
    create_launch_directory,
    state_root_directory,
)
from pxpipe_proxy.proxy_process import (
    PICTURE_CONTEXT_MODEL,
    PROXY_HOST,
    ProxyStartupError,
    free_loopback_port,
    running_proxy,
)

SIGNALS_FORWARDED_TO_CLAUDE = (signal.SIGTERM, signal.SIGHUP)
SIGNALS_ENDING_THE_LAUNCH_BEFORE_CLAUDE_STARTS = (signal.SIGTERM, signal.SIGHUP)


def contains_model_option(claude_arguments: Sequence[str]) -> bool:
    return any(
        argument == "--model" or argument.startswith("--model=")
        for argument in claude_arguments
    )


def with_default_model(claude_arguments: Sequence[str]) -> list[str]:
    if contains_model_option(claude_arguments):
        return list(claude_arguments)
    return ["--model", PICTURE_CONTEXT_MODEL, *claude_arguments]


def end_launch_on_signal(received_signal: int, _frame: object) -> None:
    raise SystemExit(128 + received_signal)


def leave_interrupt_to_claude(_received_signal: int, _frame: object) -> None:
    return None


def exit_code_for(return_code: int) -> int:
    return 128 - return_code if return_code < 0 else return_code


def run_claude(
    claude_binary: str, claude_arguments: Sequence[str], environment: dict[str, str]
) -> int:
    signal.signal(signal.SIGINT, leave_interrupt_to_claude)
    claude_process = subprocess.Popen(
        [claude_binary, *claude_arguments], env=environment
    )

    def forward_signal(received_signal: int, _frame: object) -> None:
        try:
            claude_process.send_signal(received_signal)
        except OSError:
            pass

    for forwarded in SIGNALS_FORWARDED_TO_CLAUDE:
        signal.signal(forwarded, forward_signal)
    return exit_code_for(claude_process.wait())


def main(argv: Sequence[str] | None = None) -> int:
    claude_arguments = list(sys.argv[1:] if argv is None else argv)
    if os.environ.get("ANTHROPIC_BASE_URL"):
        print(
            "claude-pxpipe: ANTHROPIC_BASE_URL is already set; unset it to route "
            "this session through a private pxpipe proxy.",
            file=sys.stderr,
        )
        return 2

    proxy_binary = os.environ["CLAUDE_PXPIPE_PROXY_BINARY"]
    claude_binary = os.environ["CLAUDE_PXPIPE_CLAUDE_BINARY"]
    startup_timeout_seconds = float(
        os.environ["CLAUDE_PXPIPE_PROXY_STARTUP_TIMEOUT_SECONDS"]
    )

    for ending in SIGNALS_ENDING_THE_LAUNCH_BEFORE_CLAUDE_STARTS:
        signal.signal(ending, end_launch_on_signal)

    launch_directory = create_launch_directory(state_root_directory())
    port = free_loopback_port()
    try:
        with running_proxy(
            proxy_binary, launch_directory, port, startup_timeout_seconds
        ):
            claude_environment = {
                **os.environ,
                "ANTHROPIC_BASE_URL": f"http://{PROXY_HOST}:{port}",
            }
            return run_claude(
                claude_binary,
                with_default_model(claude_arguments),
                claude_environment,
            )
    except ProxyStartupError as error:
        print(f"claude-pxpipe: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

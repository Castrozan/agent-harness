import argparse
import os
from pathlib import Path

from supervised_session import nodes
from supervised_session.observation.redaction import DEFAULT_EVENT_COUNT
from supervised_session.board import (
    NO_SESSION,
    BoardError,
    resolve_session_key,
    state_directory_for,
)

REPLIES_WITHOUT_SESSION = {"card": "", "inspect": NO_SESSION}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dotfiles-session",
        description="Drive a supervised session for the calling agent session.",
    )
    parser.add_argument(
        "--session",
        default="",
        help="session id, defaulting to CLAUDE_CODE_SESSION_ID then CODEX_THREAD_ID",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    starting = commands.add_parser(
        "start", help="start a new supervised run toward a goal"
    )
    starting.add_argument(
        "--check",
        default="",
        help="one plain whole-project test or lint command that judges the result",
    )
    starting.add_argument(
        "--provider",
        default="",
        help="harness that runs the agent steps, defaulting to the calling harness",
    )
    starting.add_argument(
        "--min-tier",
        choices=["medium", "large"],
        default="",
        help=(
            "rebind lower model tiers to this tier for this run only; effort stays "
            "as each role pins it; `archon ai tier list` prints the tier to model "
            "mapping"
        ),
    )
    starting.add_argument("goal", help="outcome the run works toward")
    steering = commands.add_parser(
        "steer", help="send new direction to the running session"
    )
    steering.add_argument("text", help="direction for the next lap")
    answering = commands.add_parser("answer", help="answer an open board question")
    answering.add_argument("question", help="id of the question being answered")
    answering.add_argument("text", help="the answer")
    commands.add_parser("wait", help="block until the run needs attention or ends")
    carding = commands.add_parser(
        "card",
        help="show the session card, listing each role's provider, model and effort",
    )
    carding.add_argument(
        "--once-when-finished",
        action="store_true",
        help="show a finished run's card only the first time",
    )
    carding.add_argument(
        "--while-running",
        action="store_true",
        help="show the card only while the run is still going",
    )
    inspecting = commands.add_parser(
        "inspect",
        help=(
            "show what each role is doing now, the board, a task's diff and check "
            "output, spend and a stuck signal"
        ),
    )
    inspecting.add_argument(
        "subject",
        nargs="?",
        default="",
        help="a task id such as T3, or a step such as plan or work_2; omit for the overview",
    )
    inspecting.add_argument(
        "--events",
        type=int,
        default=DEFAULT_EVENT_COUNT,
        help="how many recent events of a step to show",
    )
    commands.add_parser("stop", help="cancel the active run")
    return parser


def run_command(options: argparse.Namespace, state_directory: Path) -> list[str]:
    from supervised_session import session

    if options.command == "card":
        return [
            session.card(
                state_directory, options.once_when_finished, options.while_running
            )
        ]
    if options.command == "inspect":
        return [session.inspect(state_directory, options.subject, options.events)]
    actions = {
        "start": lambda: session.start(
            state_directory,
            options.goal,
            options.check,
            options.provider,
            options.min_tier,
        ),
        "steer": lambda: session.steer(state_directory, options.text),
        "answer": lambda: session.answer(
            state_directory, options.question, options.text
        ),
        "wait": lambda: session.wait(state_directory),
        "stop": lambda: session.stop(state_directory),
    }
    return [actions[options.command](), session.card(state_directory)]


def run_command_or_exit(
    options: argparse.Namespace, state_directory: Path
) -> list[str]:
    try:
        return run_command(options, state_directory)
    except BoardError as error:
        raise SystemExit(str(error)) from None


def print_lines(lines: list[str]) -> None:
    text = "\n".join(filter(None, lines))
    if text:
        print(text)


def main(arguments: list[str]) -> int:
    if arguments[:1] == ["node"]:
        return nodes.main(arguments[1:])
    options = build_parser().parse_args(arguments)
    state_directory = state_directory_for(
        resolve_session_key(options.session, os.environ), os.environ
    )
    if options.command in REPLIES_WITHOUT_SESSION and not state_directory.is_dir():
        print_lines([REPLIES_WITHOUT_SESSION[options.command]])
        return 0
    print_lines(run_command_or_exit(options, state_directory))
    return 0

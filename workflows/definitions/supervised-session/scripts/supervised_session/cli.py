import argparse
import os
from pathlib import Path

from supervised_session import nodes
from supervised_session.board import (
    BoardError,
    resolve_session_key,
    state_directory_for,
)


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
    starting = commands.add_parser("start")
    starting.add_argument("--check", default="")
    starting.add_argument("--provider", default="")
    starting.add_argument("goal")
    commands.add_parser("steer").add_argument("text")
    answering = commands.add_parser("answer")
    answering.add_argument("question")
    answering.add_argument("text")
    commands.add_parser("wait")
    carding = commands.add_parser("card")
    carding.add_argument("--once-when-finished", action="store_true")
    carding.add_argument("--while-running", action="store_true")
    commands.add_parser("stop")
    return parser


def run_command(options: argparse.Namespace, state_directory: Path) -> list[str]:
    from supervised_session import session

    if options.command == "card":
        return [
            session.card(
                state_directory, options.once_when_finished, options.while_running
            )
        ]
    actions = {
        "start": lambda: session.start(
            state_directory, options.goal, options.check, options.provider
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
    if options.command == "card" and not state_directory.is_dir():
        return 0
    print_lines(run_command_or_exit(options, state_directory))
    return 0

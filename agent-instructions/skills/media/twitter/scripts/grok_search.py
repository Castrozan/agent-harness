import argparse
import json
import sys

from grok_chrome_devtools import ChromeDevtools
from grok_conversation import (
    GROK_MODES,
    GrokSearchError,
    checked_answer,
    conversation_page_function,
    conversation_request_body,
    format_answer,
)

GROK_HOME_URL = "https://grok.com/"
COMMAND_TIMEOUT_MARGIN_SECONDS = 30


def close_page_keeping_answer(devtools, page_identifier):
    try:
        devtools.close_page(page_identifier)
    except GrokSearchError as error:
        print(f"grok-search: left tab {page_identifier} open: {error}", file=sys.stderr)


def ask_grok(prompt, mode, timeout_seconds, devtools=None):
    devtools = devtools or ChromeDevtools(
        timeout_seconds + COMMAND_TIMEOUT_MARGIN_SECONDS
    )
    devtools.connect()
    page_identifier = devtools.open_background_page(GROK_HOME_URL)
    try:
        answer = devtools.evaluate(
            page_identifier,
            conversation_page_function(
                conversation_request_body(prompt, mode), timeout_seconds
            ),
        )
    finally:
        close_page_keeping_answer(devtools, page_identifier)
    return checked_answer(answer)


def parse_command_line(arguments):
    parser = argparse.ArgumentParser(
        prog="grok-search",
        description=(
            "Ask Grok on grok.com through the logged-in Chrome Global session over Chrome DevTools. "
            "Grok searches X and the web live; chats are temporary and stay out of history."
        ),
    )
    parser.add_argument("prompt")
    parser.add_argument("--mode", choices=sorted(GROK_MODES), default="expert")
    parser.add_argument("--timeout", type=int, default=300, metavar="SECONDS")
    parser.add_argument(
        "--json",
        action="store_true",
        help="print the answer, model, and every searched X post and web result as JSON",
    )
    return parser.parse_args(arguments)


def main(arguments=None):
    options = parse_command_line(arguments)
    try:
        answer = ask_grok(options.prompt, GROK_MODES[options.mode], options.timeout)
    except GrokSearchError as error:
        print(f"grok-search: {error}", file=sys.stderr)
        return error.exit_code
    if options.json:
        print(json.dumps(answer, ensure_ascii=False, indent=2))
    else:
        print(format_answer(answer))
    return 0


if __name__ == "__main__":
    sys.exit(main())

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

GROK_BINARY_VARIABLE = "GROK_SEARCH_BINARY"
GROK_EXIT_CODE = 1
SIGNED_OUT_EXIT_CODE = 2
REASONING_EFFORT_BY_MODE = {"fast": "low", "auto": "medium", "expert": "high"}
TURN_LIMIT_BY_DEPTH = {False: 12, True: 40}
TOOLS_THAT_ACT_ON_THE_MACHINE = "search_tool,use_tool,run_terminal_cmd,task,search_replace,write"
X_POST_PATTERN = re.compile(
    r"https://(?:x|twitter)\.com/([A-Za-z0-9_]{1,15})/status/(\d+)"
)
EVIDENCE_RULES = (
    "Answer from live searches of X and the web, never from memory alone. "
    "Cite every X post you rely on by its full https://x.com/<handle>/status/<id> URL "
    "with the author handle and the post date, and cite web pages by URL. "
    "Never edit files or run commands."
)
DEEP_RESEARCH_RULES = (
    " Research in depth: run several distinct searches, read the primary sources, "
    "look for disconfirming evidence, and state what stays uncertain."
)


class GrokSearchError(Exception):
    def __init__(self, message, exit_code=GROK_EXIT_CODE):
        super().__init__(message)
        self.exit_code = exit_code


def grok_command(prompt, mode, deep):
    rules = EVIDENCE_RULES + (DEEP_RESEARCH_RULES if deep else "")
    return [
        os.environ.get(GROK_BINARY_VARIABLE, "grok"),
        "--single",
        prompt,
        "--output-format",
        "json",
        "--no-memory",
        "--reasoning-effort",
        REASONING_EFFORT_BY_MODE[mode],
        "--max-turns",
        str(TURN_LIMIT_BY_DEPTH[deep]),
        "--disallowed-tools",
        TOOLS_THAT_ACT_ON_THE_MACHINE,
        "--rules",
        rules,
    ]


def run_grok(command, timeout_seconds):
    with tempfile.TemporaryDirectory(prefix="grok-search-") as working_directory:
        try:
            completed = subprocess.run(
                command,
                cwd=working_directory,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                stdin=subprocess.DEVNULL,
            )
        except FileNotFoundError as error:
            raise GrokSearchError(f"Grok client not found: {command[0]}") from error
        except subprocess.TimeoutExpired as error:
            raise GrokSearchError(
                f"Grok did not answer within {timeout_seconds} seconds"
            ) from error
    return completed.stdout


def raise_for_failed_run(result):
    if result.get("type") == "error":
        message = result.get("message", "unknown error")
        exit_code = (
            SIGNED_OUT_EXIT_CODE if "Not signed in" in message else GROK_EXIT_CODE
        )
        raise GrokSearchError(message, exit_code)
    if result.get("is_error"):
        raise GrokSearchError(
            f"Grok stopped early: {result.get('stopReason', 'unknown reason')}"
        )


def parse_result(output):
    lines = output.splitlines()
    if not output.strip():
        raise GrokSearchError("Grok printed no result")
    object_starts = [index for index, line in enumerate(lines) if line.startswith("{")]
    result_text = "\n".join(lines[object_starts[-1] :]) if object_starts else output
    try:
        result = json.loads(result_text)
    except json.JSONDecodeError as error:
        raise GrokSearchError(f"Grok printed an unreadable result: {error}") from error
    raise_for_failed_run(result)
    return result


def cited_posts(text):
    unique_posts = {}
    for match in X_POST_PATTERN.finditer(text):
        username, status_identifier = match.groups()
        url = f"https://x.com/{username}/status/{status_identifier}"
        unique_posts.setdefault(url, {"url": url, "username": username})
    return list(unique_posts.values())


def build_answer(result):
    message = result.get("text") or ""
    return {
        "message": message,
        "xposts": cited_posts(message),
        "usage": result.get("usage"),
        "turns": result.get("num_turns"),
    }


def ask_grok(prompt, mode, deep, timeout_seconds):
    output = run_grok(grok_command(prompt, mode, deep), timeout_seconds)
    return build_answer(parse_result(output))


def format_answer(answer):
    lines = [answer["message"].strip()]
    if answer["xposts"]:
        lines += ["", f"X posts Grok cited ({len(answer['xposts'])}):"]
        lines += [f"- {post['url']} @{post['username']}" for post in answer["xposts"]]
    return "\n".join(lines)


def parse_command_line(arguments):
    parser = argparse.ArgumentParser(
        prog="grok-search",
        description=(
            "Ask Grok through the Grok client signed in to Lucas's subscription. "
            "Grok searches X and the web live and cites the posts it relied on. Say 'search X' with a "
            "time window and ask for each post's URL, author and date, or it may answer from memory."
        ),
        epilog=(
            "Exit code 2 means signed out: run `grok login --device-auth` and have Lucas confirm the "
            "code. On a rate limit retry with --mode auto."
        ),
    )
    parser.add_argument("prompt")
    parser.add_argument(
        "--mode", choices=sorted(REASONING_EFFORT_BY_MODE), default="expert"
    )
    parser.add_argument(
        "--deep",
        action="store_true",
        help="multi-search deep research; slower and spends more of the allowance",
    )
    parser.add_argument("--timeout", type=int, default=300, metavar="SECONDS")
    parser.add_argument(
        "--json",
        action="store_true",
        help="print the answer, every cited X post, and the tokens the call spent as JSON",
    )
    return parser.parse_args(arguments)


def main(arguments=None):
    options = parse_command_line(arguments)
    try:
        answer = ask_grok(options.prompt, options.mode, options.deep, options.timeout)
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

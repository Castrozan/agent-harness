import argparse
import json
import subprocess
import sys
import uuid
from pathlib import Path


def invoke(arguments):
    result = subprocess.run(arguments, text=True, capture_output=True, timeout=150)
    output = result.stdout.strip()
    if result.returncode or output.startswith("Error:"):
        raise ValueError(result.stderr.strip() or output)
    return output


def page_id(pages, marker):
    matches = [page["id"] for page in pages if page["url"] == marker]
    if len(matches) != 1:
        raise ValueError(
            f"Expected one task tab matching {marker}. Inspect list_pages before retrying."
        )
    return str(matches[0])


def headless_page(run):
    status = run(["chrome-devtools", "status"])
    if "not running" not in status:
        raise ValueError(
            "Worker already running. Reuse your owned page or finish the previous task."
        )
    run(["chrome-devtools", "start", "--headless"])
    try:
        return activate_page(run)
    except (ValueError, KeyError, OSError, subprocess.TimeoutExpired):
        run(["chrome-devtools", "stop"])
        raise


def activate_page(run):
    marker = f"about:blank#task-{uuid.uuid4().hex}"
    response = run(
        [
            "chrome-devtools",
            "new_page",
            marker,
            "--background",
            "true",
            "--output-format",
            "json",
        ]
    )
    page = page_id(json.loads(response)["pages"], marker)
    run(["chrome-devtools", "select_page", page, "--bringToFront", "true"])
    return page


def attach_worker(run):
    if "--auto-connect" in run(["chrome-devtools", "status"]):
        return
    run(["chrome-devtools", "connect"])
    if "--auto-connect" not in run(["chrome-devtools", "status"]):
        raise ValueError("This session holds a headless worker; run chrome-devtools stop")


def attached_page(run, profile):
    attach_worker(run)
    if not json.loads(
        run(["chrome-devtools", "list_pages", "--output-format", "json"])
    )["pages"]:
        raise ValueError("No attached pages")
    marker = json.loads(run(["chrome-profile", "--open", profile]))["marker"]
    response = run(["chrome-devtools", "list_pages", "--output-format", "json"])
    return page_id(json.loads(response)["pages"], marker)


def navigation_problem(output):
    problem = next(
        (line for line in output.splitlines() if line.startswith("Unable to navigate")),
        "",
    )
    if "net::ERR_" in problem:
        raise ValueError(problem)
    return problem


def page_address(page):
    path = Path(page).expanduser()
    return path.resolve().as_uri() if path.is_file() else page


def open_task(arguments, run=invoke):
    if arguments.show:
        return run(["chrome-profile", "--show", arguments.url])
    if arguments.headless:
        page = headless_page(run)
    else:
        page = attached_page(run, arguments.profile)
    try:
        problem = navigation_problem(
            run(["chrome-devtools", "navigate_page", page, "--url", arguments.url])
        )
        snapshot = run(["chrome-devtools", "take_snapshot", page])
        return "\n".join(filter(None, [f"Page {page}", problem, snapshot]))
    except (ValueError, KeyError, OSError, subprocess.TimeoutExpired) as error:
        raise ValueError(
            f"Task page {page} is open. Inspect it before retrying. {error}"
        ) from error


def parse_arguments(arguments):
    parser = argparse.ArgumentParser(
        prog="browser-task",
        description="Open an owned Chrome DevTools tab and return its page ID and initial snapshot.",
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--headless",
        action="store_true",
        help="Start a fresh headless worker and activate its task tab.",
    )
    mode.add_argument(
        "--profile",
        help="Work in a macOS Chrome Global profile by display name, connecting by itself.",
    )
    mode.add_argument(
        "--show",
        action="store_true",
        help="Show the user a page or file in their real Chrome, without connecting.",
    )
    parser.add_argument("url", type=page_address)
    return parser.parse_args(arguments)


if __name__ == "__main__":
    try:
        print(open_task(parse_arguments(sys.argv[1:])))
    except (ValueError, KeyError, OSError, subprocess.TimeoutExpired) as error:
        sys.exit(f"browser-task: {error}")

import argparse
import fcntl
import json
import os
import subprocess
import sys
import uuid
from contextlib import contextmanager, nullcontext
from functools import partial
from pathlib import Path
from urllib.parse import urlsplit

import chrome_profile

SHOWN_PAGES = Path.home() / ".local/state/browser-task/shown-pages.json"
LOCAL_HOSTS = (None, "localhost", "127.0.0.1")
VISIBILITY = "() => document.visibilityState"


def invoke(arguments, environment=None):
    result = subprocess.run(
        arguments, text=True, capture_output=True, timeout=150, env=environment
    )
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


@contextmanager
def real_browser(run):
    status = run(["chrome-devtools", "status"])
    if "not running" in status or "--auto-connect" in status:
        attach_worker(run)
        yield run
        return
    scope = os.environ.get("REX_BLOCK") or os.environ.get("CODEX_THREAD_ID", "")
    beside = partial(run, environment={**os.environ, "REX_BLOCK": f"{scope}:show"})
    attach_worker(beside)
    try:
        yield beside
    finally:
        beside(["chrome-devtools", "stop"])


def same_page(one, other):
    return urlsplit(one)[:3] == urlsplit(other)[:3]


def opened_by_agent(address, shown):
    local = urlsplit(address).hostname in LOCAL_HOSTS
    return any(
        address == other or (local and same_page(address, other)) for other in shown
    )


def visible(run, page):
    return '"visible"' in run(
        [
            "chrome-devtools",
            "evaluate_script",
            VISIBILITY,
            "--pageId",
            str(page),
            "--waitForStableDom",
            "false",
        ]
    )


def reusable_page(run, pages, shown, url):
    ours = [page for page in pages if opened_by_agent(page["url"], shown)]
    same = [page for page in pages if page["url"] == url]
    same += [page for page in ours if same_page(page["url"], url)]
    if same:
        return str(same[0]["id"])
    return next(
        (str(page["id"]) for page in ours if not visible(run, page["id"])), None
    )


def listed_pages(run):
    response = run(["chrome-devtools", "list_pages", "--output-format", "json"])
    return json.loads(response)["pages"]


def show_in_page(run, page, url):
    problem = navigation_problem(
        run(["chrome-devtools", "navigate_page", page, "--url", url])
    )
    focus_kept = (
        chrome_profile.focus_kept if sys.platform == "darwin" else nullcontext
    )
    with focus_kept():
        run(["chrome-devtools", "select_page", page, "--bringToFront", "true"])
        if not visible(run, page):
            raise ValueError(f"Page {page} has {url} but is behind another tab")
    return problem


def blank_page(run):
    marker = f"about:blank#task-{uuid.uuid4().hex}"
    run(["chrome-devtools", "new_page", marker, "--background", "true"])
    return page_id(listed_pages(run), marker)


def show_page(url, run):
    SHOWN_PAGES.parent.mkdir(parents=True, exist_ok=True)
    with SHOWN_PAGES.open("a+") as record:
        fcntl.flock(record, fcntl.LOCK_EX)
        record.seek(0)
        shown = json.loads(record.read() or "[]")
        with real_browser(run) as browser:
            page = reusable_page(browser, listed_pages(browser), shown, url)
            page = page or blank_page(browser)
            problem = show_in_page(browser, page, url)
            pages = listed_pages(browser)
        addresses = {entry["url"] for entry in pages}
        final = next(entry["url"] for entry in pages if str(entry["id"]) == page)
        kept = {address for address in addresses if opened_by_agent(address, shown)}
        record.seek(0)
        record.truncate()
        record.write(json.dumps(sorted(kept | {final})))
    return "\n".join(filter(None, [f"Selected in the user's Chrome: {final}", problem]))


def open_task(arguments, run=invoke):
    if arguments.show:
        return show_page(arguments.url, run)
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
        help="Show the user a page or file in their own Chrome, through Chrome DevTools.",
    )
    parser.add_argument("url", type=page_address)
    return parser.parse_args(arguments)


if __name__ == "__main__":
    try:
        print(open_task(parse_arguments(sys.argv[1:])))
    except (ValueError, KeyError, OSError, subprocess.TimeoutExpired) as error:
        sys.exit(f"browser-task: {error}")

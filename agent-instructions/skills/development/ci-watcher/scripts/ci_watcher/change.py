import argparse
import json
from pathlib import Path
import signal
import subprocess
import tempfile

from ci_watcher.change_requests import GitHubChanges, GitLabChanges
from ci_watcher.change_watch import ChangeWatch
from ci_watcher.watcher import interrupt, positive_integer
from forge.repository import resolve_repository


def arguments():
    parser = argparse.ArgumentParser(
        prog="change-watcher",
        description="Follow one pull or merge request without waking anyone: its runs, its merge, then the runs of the merged commit. Prints one verdict at the end or at the first point that needs a person.",
        epilog="Exit codes: 0 merged and every run passed, 1 stopped for a person or a failure, 2 watcher error, 124 timeout, 130 interrupted.",
    )
    parser.add_argument("change", type=positive_integer, help="request number")
    parser.add_argument(
        "--merge",
        action="store_true",
        help="merge it once its runs pass, at exactly the commit that passed; without this, wait for someone else to merge",
    )
    parser.add_argument(
        "--repo", help="full Git URL or project path; defaults to the Git upstream"
    )
    parser.add_argument("--provider", choices=["github", "gitlab"])
    parser.add_argument(
        "--timeout",
        type=positive_integer,
        default=14400,
        help="maximum wait in seconds (default: 14400)",
    )
    return parser.parse_args()


def main():
    options = arguments()
    signal.signal(signal.SIGTERM, interrupt)
    directory = Path(tempfile.mkdtemp(prefix=f"change-watcher-{options.change}-"))
    try:
        repository = resolve_repository(
            repository=options.repo, provider=options.provider
        )
        provider = GitLabChanges if repository.provider == "gitlab" else GitHubChanges
        result, status = ChangeWatch(
            repository,
            provider(repository, options.change),
            directory,
            options.timeout,
            options.merge,
        ).follow()
    except KeyboardInterrupt:
        result, status = {"outcome": "interrupted"}, 130
    except subprocess.TimeoutExpired:
        result, status = {"outcome": "timeout"}, 124
    except (
        OSError,
        ValueError,
        KeyError,
        RuntimeError,
        subprocess.CalledProcessError,
    ) as error:
        result, status = {"outcome": "error", "error": str(error)}, 2
    print(
        json.dumps({"change": options.change, **result, "exit_code": status}),
        flush=True,
    )
    return status


if __name__ == "__main__":
    raise SystemExit(main())

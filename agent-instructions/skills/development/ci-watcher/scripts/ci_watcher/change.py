import argparse
from dataclasses import dataclass, field
import json
from pathlib import Path
import signal
import subprocess
import tempfile
import time

from forge.native import capture_json, gitlab_json, gitlab_pages, project_endpoint
from forge.repository import resolve_repository
from ci_watcher.transient_failures import ConsecutiveTransientFailures
from ci_watcher.watcher import collect_verdict, interrupt, positive_integer

READ_INTERVAL_SECONDS = 30
RUN_APPEARANCE_SECONDS = 120
GITLAB_STATUSES_THAT_SETTLE_ALONE = {
    "mergeable",
    "unchecked",
    "checking",
    "preparing",
    "approvals_syncing",
    "ci_must_pass",
    "ci_still_running",
}
GITHUB_STATUSES_THAT_SETTLE_ALONE = {"CLEAN", "HAS_HOOKS", "UNSTABLE", "UNKNOWN"}


@dataclass(frozen=True)
class Change:
    state: str
    head: str
    url: str
    target: str
    merge_status: str
    needs_a_person: bool
    merged_commit: str | None = None
    head_runs: list = field(default_factory=list)


class GitLabChanges:
    def __init__(self, repository, number):
        self.repository = repository
        self.endpoint = f"{project_endpoint(repository)}/merge_requests/{number}"

    def read(self):
        request = gitlab_json(self.repository, self.endpoint)
        pipeline = request.get("head_pipeline")
        status = request["detailed_merge_status"]
        return Change(
            state={"opened": "open", "locked": "open"}.get(
                request["state"], request["state"]
            ),
            head=request["sha"],
            url=request["web_url"],
            target=request["target_branch"],
            merge_status=status,
            needs_a_person=status not in GITLAB_STATUSES_THAT_SETTLE_ALONE,
            merged_commit=request.get("merge_commit_sha")
            or request.get("squash_commit_sha")
            or request["sha"],
            head_runs=[pipeline["id"]] if pipeline else [],
        )

    def runs_after_merge(self, change):
        return [
            pipeline["id"]
            for pipeline in gitlab_pages(
                self.repository,
                f"{project_endpoint(self.repository)}/pipelines"
                f"?sha={change.merged_commit}&ref={change.target}",
            )
        ][:1]

    def merge(self, change):
        capture_json(
            [
                "glab",
                "api",
                "--method",
                "PUT",
                f"{self.endpoint}/merge",
                "--hostname",
                self.repository.hostname,
                "--raw-field",
                f"sha={change.head}",
            ]
        )


class GitHubChanges:
    def __init__(self, repository, number):
        self.repository = repository
        self.target = [str(number), "--repo", repository.url]

    def _runs(self, commit):
        return [
            run["databaseId"]
            for run in capture_json(
                [
                    "gh",
                    "run",
                    "list",
                    "--repo",
                    self.repository.url,
                    "--commit",
                    commit,
                    "--json",
                    "databaseId",
                ]
            )
        ]

    def read(self):
        request = capture_json(
            [
                "gh",
                "pr",
                "view",
                *self.target,
                "--json",
                "state,headRefOid,baseRefName,url,mergeCommit,mergeStateStatus",
            ]
        )
        status = request["mergeStateStatus"]
        return Change(
            state=request["state"].lower(),
            head=request["headRefOid"],
            url=request["url"],
            target=request["baseRefName"],
            merge_status=status,
            needs_a_person=status not in GITHUB_STATUSES_THAT_SETTLE_ALONE,
            merged_commit=(request.get("mergeCommit") or {}).get("oid"),
            head_runs=self._runs(request["headRefOid"]),
        )

    def runs_after_merge(self, change):
        return self._runs(change.merged_commit)

    def merge(self, change):
        subprocess.run(
            [
                "gh",
                "pr",
                "merge",
                *self.target,
                "--merge",
                "--match-head-commit",
                change.head,
            ],
            capture_output=True,
            text=True,
            timeout=60,
            check=True,
        )


class ChangeWatch:
    def __init__(self, repository, changes, directory, timeout, may_merge):
        self.repository = repository
        self.changes = changes
        self.directory = directory
        self.timeout = timeout
        self.deadline = time.monotonic() + timeout
        self.may_merge = may_merge
        self.failures = ConsecutiveTransientFailures()

    def _remaining(self):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired("change-watcher", self.timeout)
        return remaining

    def _pause(self):
        time.sleep(min(READ_INTERVAL_SECONDS, self._remaining()))

    def _read(self, reader, *values):
        while True:
            try:
                answer = reader(*values)
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
                self.failures.record(f"reading the change failed: {error}")
                self._pause()
                continue
            self.failures.reset()
            return answer

    def _failed_run(self, runs):
        for run in runs:
            directory = self.directory / str(run)
            directory.mkdir(exist_ok=True)
            result, status = collect_verdict(
                self.repository,
                run,
                directory,
                self._remaining(),
                stop_at_manual_job=True,
            )
            if status:
                return {
                    "run_url": result["url"],
                    "conclusion": result["conclusion"],
                    "logs": str(directory),
                }
        return None

    def _runs_once_they_appear(self, read_runs):
        appearance_deadline = time.monotonic() + RUN_APPEARANCE_SECONDS
        while True:
            runs = self._read(read_runs)
            if runs or time.monotonic() >= appearance_deadline:
                return runs
            self._pause()

    def _merge(self, change):
        try:
            self.changes.merge(change)
        except subprocess.CalledProcessError as error:
            current = self._read(self.changes.read)
            if current.state != "merged" and current.head == change.head:
                reason = (error.stderr or error.stdout or "").strip()
                return {"outcome": "needs a person", "merge_error": reason[-500:]}
        return None

    def _until_merged(self):
        passed_head = None
        while True:
            change = self._read(self.changes.read)
            if change.state != "open":
                return change, None
            if change.head != passed_head:
                runs = self._runs_once_they_appear(
                    lambda: self.changes.read().head_runs
                )
                failure = self._failed_run(runs)
                if self._read(self.changes.read).head != change.head:
                    continue
                if failure:
                    return change, {"outcome": "failed before merge", **failure}
                passed_head = change.head
                continue
            if self.may_merge:
                stopped = (
                    {"outcome": "needs a person"}
                    if change.needs_a_person
                    else self._merge(change)
                )
                if stopped:
                    return change, stopped
            self._pause()

    def follow(self):
        change, stopped = self._until_merged()
        summary = {"url": change.url, "merge_status": change.merge_status}
        if stopped:
            return {**summary, **stopped}, 1
        if change.state != "merged":
            return {**summary, "outcome": f"{change.state} without merging"}, 1
        summary.update(merged_commit=change.merged_commit)
        runs = self._runs_once_they_appear(
            lambda: self.changes.runs_after_merge(change)
        )
        failure = self._failed_run(runs)
        if failure:
            return {**summary, "outcome": "failed after merge", **failure}, 1
        outcome = "merged and passed" if runs else "merged, no run followed"
        return {**summary, "outcome": outcome}, 0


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

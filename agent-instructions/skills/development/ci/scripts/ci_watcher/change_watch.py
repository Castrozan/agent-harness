import subprocess
import time

from ci_watcher.transient_failures import (
    REMOTE_READ_FAILURES,
    ConsecutiveTransientFailures,
)
from ci_watcher.watcher import collect_verdict

READ_INTERVAL_SECONDS = 30
RUN_APPEARANCE_SECONDS = 120


class ChangeWatch:
    def __init__(self, repository, changes, directory, timeout, may_merge):
        self.repository = repository
        self.changes = changes
        self.directory = directory
        self.timeout = timeout
        self.deadline = time.monotonic() + timeout
        self.may_merge = may_merge
        self.failures = ConsecutiveTransientFailures()
        self.slower_jobs = []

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
            except REMOTE_READ_FAILURES as error:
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
            self.slower_jobs.extend(result.get("slower_than_usual", []))
        return None

    def _runs_once_they_appear(self, read_runs):
        appearance_deadline = time.monotonic() + RUN_APPEARANCE_SECONDS
        while True:
            runs = self._read(read_runs)
            if runs or time.monotonic() >= appearance_deadline:
                return runs
            self._pause()

    def _refused_merge(self, change, error):
        current = self._read(self.changes.read)
        if current.state == "merged" or current.head != change.head:
            return None
        reason = (error.stderr or error.stdout or "").strip()
        return {"outcome": "needs a person", "merge_error": reason[-500:]}

    def _merge_when_allowed(self, change):
        if not self.may_merge:
            return None
        if change.needs_a_person:
            return {"outcome": "needs a person"}
        try:
            self.changes.merge(change)
        except subprocess.CalledProcessError as error:
            return self._refused_merge(change, error)
        return None

    def _merge_or_pause(self, change):
        stopped = self._merge_when_allowed(change)
        if not stopped:
            self._pause()
        return stopped

    def _check_head(self, change):
        runs = self._runs_once_they_appear(lambda: self.changes.read().head_runs)
        failure = self._failed_run(runs)
        if self._read(self.changes.read).head != change.head:
            return None, None
        if failure:
            return None, {"outcome": "failed before merge", **failure}
        return change.head, None

    def _until_merged(self):
        passed_head = None
        while True:
            change = self._read(self.changes.read)
            if change.state != "open":
                return change, None
            if change.head != passed_head:
                passed_head, stopped = self._check_head(change)
            else:
                stopped = self._merge_or_pause(change)
            if stopped:
                return change, stopped

    def _slowdown(self):
        return {"slower_than_usual": self.slower_jobs} if self.slower_jobs else {}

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
        return {**summary, "outcome": outcome, **self._slowdown()}, 0

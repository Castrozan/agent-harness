from dataclasses import replace
import subprocess

import pytest

from ci_watcher import change_watch
from ci_watcher.change_requests import Change
from forge.repository import Repository

OPEN = Change(
    state="open",
    head="reviewed",
    url="change/7",
    target="main",
    merge_status="mergeable",
    needs_a_person=False,
    head_runs=[1],
)


class RecordedChanges:
    def __init__(self, current, merge_error=None):
        self.current = current
        self.merge_error = merge_error
        self.merged_heads = []

    def read(self):
        return self.current

    def merge(self, requested):
        if self.merge_error:
            raise subprocess.CalledProcessError(1, "merge", stderr=self.merge_error)
        self.merged_heads.append(requested.head)
        self.current = replace(self.current, state="merged", merged_commit="landed")

    def runs_after_merge(self, merged):
        return [2]


@pytest.fixture
def follow(monkeypatch, tmp_path):
    monkeypatch.setattr(change_watch.time, "sleep", lambda seconds: None)

    def run(changes, failing=(), during_run=None, may_merge=True):
        watched = []

        def verdict(repository, number, directory, timeout, stop_at_manual_job):
            watched.append(number)
            if during_run:
                during_run(number)
            failed = number in failing
            return {
                "url": f"run/{number}",
                "conclusion": "failed" if failed else "success",
            }, int(failed)

        monkeypatch.setattr(change_watch, "collect_verdict", verdict)
        repository = Repository("gitlab", "gitlab.example", "group/project")
        result, status = change_watch.ChangeWatch(
            repository, changes, tmp_path, 60, may_merge
        ).follow()
        return result, status, watched

    return run


def test_one_verdict_covers_runs_merge_and_runs_after_merge(follow):
    changes = RecordedChanges(OPEN)
    result, status, watched = follow(changes)
    assert (result["outcome"], status) == ("merged and passed", 0)
    assert watched == [1, 2]
    assert changes.merged_heads == ["reviewed"]


@pytest.mark.parametrize(
    "failing,outcome,merged_heads",
    [(1, "failed before merge", []), (2, "failed after merge", ["reviewed"])],
)
def test_failure_stops_the_chain_where_it_happened(
    follow, failing, outcome, merged_heads
):
    changes = RecordedChanges(OPEN)
    result, status, _ = follow(changes, failing=[failing])
    assert (result["outcome"], result["run_url"], status) == (
        outcome,
        f"run/{failing}",
        1,
    )
    assert changes.merged_heads == merged_heads


def test_commit_pushed_during_a_run_is_watched_before_it_is_merged(follow):
    changes = RecordedChanges(OPEN)

    def push(number):
        if number == 1:
            changes.current = replace(OPEN, head="pushed later", head_runs=[3])

    _, status, watched = follow(changes, during_run=push)
    assert status == 0
    assert watched == [1, 3, 2]
    assert changes.merged_heads == ["pushed later"]


@pytest.mark.parametrize(
    "current,merge_error",
    [
        (replace(OPEN, needs_a_person=True, merge_status="not_approved"), None),
        (OPEN, "405 Method Not Allowed"),
    ],
)
def test_refused_merge_goes_to_a_person(follow, current, merge_error):
    changes = RecordedChanges(current, merge_error)
    result, status, _ = follow(changes)
    assert (result["outcome"], status) == ("needs a person", 1)
    assert changes.merged_heads == []


def test_without_permission_it_never_merges(follow, monkeypatch):
    changes = RecordedChanges(OPEN)

    def closed_by_someone(seconds):
        changes.current = replace(OPEN, state="closed")

    monkeypatch.setattr(change_watch.time, "sleep", closed_by_someone)
    result, status, _ = follow(changes, may_merge=False)
    assert (result["outcome"], status) == ("closed without merging", 1)
    assert changes.merged_heads == []

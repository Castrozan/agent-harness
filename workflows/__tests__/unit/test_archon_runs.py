import subprocess

import pytest

import archon_runs
from archon_runs import run_archon_json, wait_for_run


def completed_with(stdout, stderr=""):
    return subprocess.CompletedProcess(["archon"], 0, stdout=stdout, stderr=stderr)


def hang(*_, **keywords):
    raise subprocess.TimeoutExpired("archon", keywords["timeout"])


@pytest.mark.parametrize(
    ("archon", "message"),
    [
        (
            lambda *_, **__: completed_with(
                '{"ok": false, "error": "No default provider"}'
            ),
            "No default provider",
        ),
        (
            lambda *_, **__: completed_with("", "Error: Not in a git repository."),
            "Not in a git repository",
        ),
        (hang, "no answer within 120 seconds"),
    ],
    ids=["refused request", "non-json output", "silent archon"],
)
def test_a_failed_archon_request_exits_with_its_reason(monkeypatch, archon, message):
    monkeypatch.setattr(subprocess, "run", archon)
    with pytest.raises(SystemExit, match=message):
        run_archon_json(["archon"])


def test_a_wait_that_outlives_its_bound_still_reports(monkeypatch):
    monkeypatch.setattr(subprocess, "run", hang)
    assert wait_for_run("r1") is None
    assert archon_runs.MAXIMUM_WAIT_SECONDS < 600

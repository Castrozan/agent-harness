import json
import subprocess

import pytest

from ci_watcher import watcher as ci_watcher


@pytest.mark.parametrize(
    "conclusion,status",
    [("success", 0), ("failure", 1), ("cancelled", 1), ("skipped", 1), ("neutral", 1)],
)
def test_collects_one_terminal_verdict_and_all_job_logs(
    github_run, tmp_path, capsys, conclusion, status
):
    result, process, calls = github_run
    result["conclusion"] = conclusion
    process.wait.return_value = status

    assert ci_watcher.watch(42, "owner/repository") == status

    retained = json.loads((tmp_path / "result.json").read_text())
    assert retained["conclusion"] == conclusion
    assert retained["jobs"] == result["jobs"]
    assert retained["attempt"] == 2
    assert (
        tmp_path / "run.log"
    ).read_text() == "first job evidence\nsecond job evidence\n"
    assert calls[0] == [
        "gh",
        "run",
        "watch",
        "42",
        "--repo",
        "https://github.com/owner/repository",
        "--compact",
        "--exit-status",
        "--interval",
        "30",
    ]
    assert calls[-1][-3:] == ["--attempt", "2", "--log"]
    assert len(capsys.readouterr().out.splitlines()) == 2
    process.wait.assert_called_once_with(timeout=pytest.approx(3600, abs=5))


@pytest.mark.parametrize(
    "waits,status,outcome,kills",
    [
        ([KeyboardInterrupt(), 0], 130, "interrupted", 0),
        ([subprocess.TimeoutExpired("gh", 10), 0], 124, "timeout", 0),
        (
            [
                subprocess.TimeoutExpired("gh", 10),
                subprocess.TimeoutExpired("gh", 5),
                0,
            ],
            124,
            "timeout",
            1,
        ),
    ],
)
def test_interruption_stops_only_the_local_watcher(
    github_run, tmp_path, waits, status, outcome, kills
):
    _, process, calls = github_run
    process.wait.side_effect = waits
    assert ci_watcher.watch(42, timeout=10) == status
    process.terminate.assert_called_once_with()
    assert process.kill.call_count == kills
    assert len(calls) == 1
    assert json.loads((tmp_path / "result.json").read_text())["outcome"] == outcome


def test_missing_log_evidence_is_a_watcher_error(github_run, monkeypatch, tmp_path):
    result, _, _ = github_run

    def unavailable(command, **options):
        if "--json" in command:
            return subprocess.CompletedProcess(command, 0, json.dumps(result))
        raise subprocess.CalledProcessError(1, command)

    monkeypatch.setattr(ci_watcher.subprocess, "run", unavailable)

    assert ci_watcher.watch(42) == 2

    assert json.loads((tmp_path / "result.json").read_text())["outcome"] == "error"

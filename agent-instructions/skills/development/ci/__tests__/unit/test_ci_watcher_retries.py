import json
import subprocess

import pytest

from ci_watcher import github
from ci_watcher import watcher as ci_watcher


@pytest.mark.parametrize(
    "watch_exits,run_statuses,outcome,status,watch_count",
    [
        ([1, 0], ["in_progress"], "passed", 0, 2),
        ([1], ["completed"], "passed", 0, 1),
        ([1] * 8 + [0], ["in_progress"] * 8, "passed", 0, 9),
        ([1] * 5, ["unreachable"] * 5, "error", 2, 5),
        ([1, 0], ["hung"], "passed", 0, 2),
        ([1, 0], ["restarted"], "passed", 0, 2),
    ],
)
def test_a_dropped_watch_restarts_until_the_status_read_fails_five_in_a_row(
    github_run,
    monkeypatch,
    tmp_path,
    watch_exits,
    run_statuses,
    outcome,
    status,
    watch_count,
):
    result, process, calls = github_run
    process.wait.side_effect = watch_exits
    statuses = iter(run_statuses)
    restarted = {**result, "status": "queued", "conclusion": ""}
    verdict_reads = iter(
        [
            subprocess.CalledProcessError(1, "gh"),
            *[restarted for run_status in run_statuses if run_status == "restarted"],
            result,
        ]
    )
    monkeypatch.setattr(github.time, "sleep", lambda seconds: None)

    def finish(command, **options):
        calls.append(command)
        if command[-2:] == ["--json", "status,conclusion"]:
            run_status = next(statuses)
            if run_status == "unreachable":
                raise subprocess.CalledProcessError(1, command)
            if run_status == "hung":
                raise subprocess.TimeoutExpired(command, options["timeout"])
            if run_status == "restarted":
                return subprocess.CompletedProcess(
                    command,
                    0,
                    json.dumps({"status": "completed", "conclusion": "failure"}),
                )
            conclusion = "success" if run_status == "completed" else ""
            return subprocess.CompletedProcess(
                command, 0, json.dumps({"status": run_status, "conclusion": conclusion})
            )
        if "--json" in command:
            verdict = next(verdict_reads)
            if isinstance(verdict, Exception):
                raise verdict
            return subprocess.CompletedProcess(command, 0, json.dumps(verdict))
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(ci_watcher.subprocess, "run", finish)

    assert ci_watcher.watch(42) == status

    assert json.loads((tmp_path / "result.json").read_text())["outcome"] == outcome
    assert [command[2] for command in calls].count("watch") == watch_count

import json
import shutil
import time

from main import main
from parsing.time_intervals import Interval
from reporting.daily_trend_report import day_slices


def test_main_reports_both_harnesses_and_writes_parsed_output(
    tmp_path,
    monkeypatch,
    capsys,
    latency_claude_session_path,
    latency_codex_rollout_path,
):
    home = tmp_path / "home"
    shutil.copytree(tmp_path / ".claude", home / ".claude")
    shutil.copytree(tmp_path / ".codex", home / ".codex")
    monkeypatch.setenv("HOME", str(home))
    parsed_output = tmp_path / "parsed.json"

    exit_code = main(["--days", "36500", "--parsed-output", str(parsed_output)])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "files: 2 modified in last 36500 days" in captured.err
    assert "## claude: 1 sessions, 0 subagent transcripts" in captured.out
    assert "## codex: 1 sessions, 0 subagent transcripts" in captured.out
    assert "| Bash | 1 | 0.0h | 100.0% | 2.00 | 2.0 | 2 | 2 |" in captured.out
    assert "| shell | 1 | 0.0h | 100.0% | 2.00 | 2.0 | 2 | 2 |" in captured.out
    assert "| git status | 1 | 2.00 | 2.00 | 0m |" in captured.out
    assert "| ls | 1 | 2.00 | 2.00 | 0m |" in captured.out
    assert "validation vs Codex-reported wall time: 1 calls" in captured.out
    parsed = json.loads(parsed_output.read_text())
    assert sorted(timeline["harness"] for timeline in parsed) == ["claude", "codex"]

    monkeypatch.setenv("TZ", "UTC")
    time.tzset()
    main(["--days", "36500", "--trend"])

    trend = capsys.readouterr().out
    assert trend.count("| day | sessions | active |") == 2
    assert trend.count("| 2026-01-01 | 1 | 0.0h |") == 2
    assert "git status" not in trend

    main(["--days", "36500", "--snapshot"])

    snapshot = json.loads(capsys.readouterr().out)
    assert snapshot["windowDays"] == 36500
    assert [harness["harness"] for harness in snapshot["harnesses"]] == [
        "claude",
        "codex",
    ]
    (claude_day,) = snapshot["harnesses"][0]["days"]
    assert claude_day == {
        "day": "2026-01-01",
        "sessionCount": 1,
        "activeSeconds": 7.0,
        "modelSeconds": 5.0,
        "toolBlockedSeconds": 2.0,
        "delegationSeconds": 0.0,
        "harnessGapSeconds": 0.0,
    }

    midnight = 1767225600
    assert list(day_slices(Interval(midnight - 10, midnight + 20))) == [
        ("2025-12-31", 10),
        ("2026-01-01", 20),
    ]

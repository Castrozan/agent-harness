from parsing.claude_transcript import parse_claude_transcript
from parsing.codex_rollout import parse_codex_rollout
from reporting.latency_report import build_report


def test_report_without_any_sessions_says_no_sessions_for_each_harness():
    report = build_report([])

    assert "## claude: 0 sessions, 0 subagent transcripts\n\nno sessions" in report
    assert "## codex: 0 sessions, 0 subagent transcripts\n\nno sessions" in report


def test_report_with_one_harness_keeps_its_tables_and_marks_the_other_empty(
    latency_claude_session_path,
):
    timeline = parse_claude_transcript(str(latency_claude_session_path))

    report = build_report([timeline])

    assert "| model phase | time | share | p50 s | p90 s |" in report
    assert "## codex: 0 sessions, 0 subagent transcripts\n\nno sessions" in report


def test_report_without_recorded_request_starts_says_no_sessions_for_model_section(
    tmp_path, latency_write_jsonl
):
    path = latency_write_jsonl(
        tmp_path / "session.jsonl",
        [
            {
                "type": "assistant",
                "timestamp": "2026-01-01T00:00:10.000Z",
                "requestId": "request-1",
                "thinkingDurationMs": 4000,
                "message": {"content": [{"type": "text", "text": "hi"}]},
            }
        ],
    )

    report = build_report([parse_claude_transcript(str(path))])

    assert "model requests: 1 (0 with recorded request start)\n\nno sessions" in report


def test_report_for_codex_rollout_without_model_items_does_not_divide_by_zero(
    tmp_path, latency_write_jsonl
):
    path = latency_write_jsonl(
        tmp_path / ".codex" / "rollout.jsonl",
        [
            {
                "timestamp": "2026-01-01T00:00:00.000Z",
                "type": "event_msg",
                "payload": {"type": "task_started"},
            }
        ],
    )

    report = build_report([parse_codex_rollout(str(path))])

    assert "## codex: 1 sessions, 0 subagent transcripts\n\nno sessions" in report
    assert "model item (gap since previous event)" not in report

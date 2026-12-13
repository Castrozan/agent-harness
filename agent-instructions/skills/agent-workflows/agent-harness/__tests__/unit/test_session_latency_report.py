from parsing.claude_transcript import parse_claude_transcript
from parsing.codex_rollout import parse_codex_rollout
from reporting.latency_report import build_report

EMPTY_HARNESS_SECTION = "{} sessions, 0 subagent transcripts\n\nno sessions"


def test_sections_without_data_print_no_sessions_instead_of_dividing_by_zero(
    tmp_path, latency_write_jsonl
):
    without_recorded_start = latency_write_jsonl(
        tmp_path / "claude.jsonl",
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
    prompt_only = latency_write_jsonl(
        tmp_path / "codex.jsonl",
        [
            {
                "timestamp": "2026-01-01T00:00:00.000Z",
                "type": "event_msg",
                "payload": {"type": "task_started"},
            }
        ],
    )

    empty_report = build_report([])
    unstarted_report = build_report(
        [parse_claude_transcript(str(without_recorded_start))]
    )
    prompt_only_report = build_report([parse_codex_rollout(str(prompt_only))])

    assert empty_report == (
        "\n## claude: " + EMPTY_HARNESS_SECTION.format(0) + "\n"
        "\n## codex: " + EMPTY_HARNESS_SECTION.format(0)
    )
    assert "(0 with recorded request start)\n\nno sessions" in unstarted_report
    assert "1 sessions, 0 subagent transcripts\n\nno sessions\nno sessions\n\n" in (
        prompt_only_report
    )

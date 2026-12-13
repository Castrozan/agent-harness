from parsing.claude_transcript import parse_claude_transcript


def test_timeline_spans_tool_calls_and_counts_request_durations_once_per_row(
    latency_claude_session_path, tmp_path, latency_write_jsonl
):
    timeline = parse_claude_transcript(str(latency_claude_session_path))

    (tool_call,) = timeline.tool_calls
    assert tool_call.name == "Bash"
    assert tool_call.command.endswith("cd /repo && git status")
    assert tool_call.duration == 2.0
    assert not tool_call.is_error
    (request,) = timeline.model_requests
    assert request.start_recorded
    assert request.duration == 5.0
    assert request.thinking_seconds == 2.0
    assert request.tool_input_streaming_seconds == 0.5
    assert request.time_to_first_block == 2.5
    assert request.output_tokens == 40
    assert request.model == "claude-test"
    assert request.tool_use_count == 1

    path = latency_write_jsonl(
        tmp_path / "session.jsonl",
        [
            {
                "type": "api-request",
                "timestamp": "2026-01-01T00:00:00.000Z",
            },
            {
                "type": "assistant",
                "timestamp": "2026-01-01T00:00:05.000Z",
                "requestId": "request-1",
                "thinkingDurationMs": 2000,
                "toolInputStreamMs": 500,
                "message": {
                    "content": [
                        {"type": "text", "text": "one"},
                        {"type": "text", "text": "two"},
                        {"type": "tool_use", "id": "toolu_1", "name": "Read"},
                    ]
                },
            },
            {
                "type": "assistant",
                "timestamp": "2026-01-01T00:00:06.000Z",
                "requestId": "request-1",
                "thinkingDurationMs": 1000,
                "message": {"content": [{"type": "text", "text": "three"}]},
            },
        ],
    )

    (request,) = parse_claude_transcript(str(path)).model_requests

    assert request.thinking_seconds == 3.0
    assert request.tool_input_streaming_seconds == 0.5
    assert request.time_to_first_block == 2.5
    assert request.tool_use_count == 1

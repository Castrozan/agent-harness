from parsing.claude_transcript import parse_claude_transcript


def test_tool_call_duration_is_result_time_minus_tool_use_time(
    latency_claude_session_path,
):
    timeline = parse_claude_transcript(str(latency_claude_session_path))

    (tool_call,) = timeline.tool_calls
    assert tool_call.name == "Bash"
    assert tool_call.command == "cd /repo && git status"
    assert tool_call.duration == 2.0
    assert not tool_call.is_error


def test_model_request_starts_at_api_request_and_splits_phases(
    latency_claude_session_path,
):
    timeline = parse_claude_transcript(str(latency_claude_session_path))

    (request,) = timeline.model_requests
    assert request.start_recorded
    assert request.duration == 5.0
    assert request.thinking_seconds == 2.0
    assert request.tool_input_streaming_seconds == 0.5
    assert request.time_to_first_block == 2.5
    assert request.output_tokens == 40
    assert request.model == "claude-test"
    assert request.tool_use_count == 1


def test_request_without_api_request_row_has_derived_start(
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

    (request,) = parse_claude_transcript(str(path)).model_requests

    assert not request.start_recorded
    assert request.duration == 4.0
    assert request.time_to_first_block is None


def test_repeated_uuid_rows_are_counted_once(tmp_path, latency_write_jsonl):
    row = {
        "type": "api-request",
        "timestamp": "2026-01-01T00:00:00.000Z",
        "uuid": "same",
    }
    path = latency_write_jsonl(tmp_path / "session.jsonl", [row, row])

    assert len(parse_claude_transcript(str(path)).api_request_starts) == 1


def test_subagent_path_marks_session_as_sidechain(tmp_path, latency_write_jsonl):
    path = latency_write_jsonl(tmp_path / "subagents" / "agent.jsonl", [])

    assert parse_claude_transcript(str(path)).is_sidechain


def test_missing_file_yields_no_timeline(tmp_path):
    assert parse_claude_transcript(str(tmp_path / "absent.jsonl")) is None


def test_row_durations_are_counted_once_per_row_not_per_content_block(
    tmp_path, latency_write_jsonl
):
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

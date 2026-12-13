import pytest
from parsing.codex_call_command import resolve_invocation
from parsing.codex_rollout import parse_codex_rollout


def test_tool_call_duration_spans_call_to_output(latency_codex_rollout_path):
    timeline = parse_codex_rollout(str(latency_codex_rollout_path))

    (tool_call,) = timeline.tool_calls
    assert tool_call.name == "shell"
    assert tool_call.command == "ls -la"
    assert tool_call.duration == 2.0
    assert not tool_call.is_error


def test_reported_wall_time_is_paired_with_derived_duration(latency_codex_rollout_path):
    timeline = parse_codex_rollout(str(latency_codex_rollout_path))

    (sample,) = timeline.wall_time_samples
    assert sample.derived_seconds == 2.0
    assert sample.reported_seconds == 2.0


def test_model_items_are_gaps_between_events(latency_codex_rollout_path):
    timeline = parse_codex_rollout(str(latency_codex_rollout_path))

    kinds_and_durations = [
        (item.kind, item.duration) for item in timeline.codex_model_items
    ]
    assert kinds_and_durations == [("tool_call", 3.0), ("message", 1.0)]
    assert {item.model for item in timeline.codex_model_items} == {"gpt-test"}
    assert len(timeline.prompt_times) == 1


@pytest.mark.parametrize(
    ("payload", "expected_command"),
    [
        ({"name": "x", "arguments": '{"cmd": "ls"}'}, "ls"),
        ({"name": "x", "arguments": '{"command": ["bash", "-lc", "ls -a"]}'}, "ls -a"),
        ({"name": "x", "input": 'exec cmd: "echo \\"hi\\""'}, 'echo "hi"'),
        ({"name": "x", "input": "cmd: `ls`"}, "ls"),
        ({"name": "x", "arguments": "not json"}, None),
        ({"name": "x", "arguments": "[]"}, None),
        ({"name": "x"}, None),
    ],
)
def test_call_command_is_recovered_from_argument_shapes(payload, expected_command):
    invocation = resolve_invocation(payload)

    assert invocation.command == expected_command
    assert invocation.name == ("shell" if expected_command else "x")

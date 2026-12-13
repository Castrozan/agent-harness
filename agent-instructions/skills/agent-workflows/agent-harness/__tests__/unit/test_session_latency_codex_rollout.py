from parsing.codex_call_command import resolve_invocation
from parsing.codex_rollout import parse_codex_rollout


def test_tool_call_spans_call_to_output_with_its_shell_command(
    latency_codex_rollout_path,
):
    timeline = parse_codex_rollout(str(latency_codex_rollout_path))

    (tool_call,) = timeline.tool_calls
    assert (tool_call.name, tool_call.command) == ("shell", "ls -la")
    assert tool_call.duration == 2.0


def test_model_items_are_gaps_between_events(latency_codex_rollout_path):
    timeline = parse_codex_rollout(str(latency_codex_rollout_path))

    kinds_and_durations = [
        (item.kind, item.duration) for item in timeline.codex_model_items
    ]
    assert kinds_and_durations == [("tool_call", 3.0), ("message", 1.0)]


def test_call_command_is_recovered_from_every_argument_shape():
    payloads_and_commands = [
        ({"name": "x", "arguments": '{"cmd": "ls"}'}, "ls"),
        ({"name": "x", "arguments": '{"command": ["bash", "-lc", "ls -a"]}'}, "ls -a"),
        ({"name": "x", "input": 'exec cmd: "echo \\"hi\\""'}, 'echo "hi"'),
        ({"name": "x", "input": "cmd: `ls`"}, "ls"),
        ({"name": "x", "arguments": "not json"}, None),
        ({"name": "x", "arguments": "[]"}, None),
        ({"name": "x", "arguments": '{"cmd": []}'}, None),
        ({"name": "x"}, None),
    ]

    observed = [
        (resolve_invocation(payload).name, resolve_invocation(payload).command)
        for payload, _ in payloads_and_commands
    ]

    assert observed == [
        ("shell" if command else "x", command) for _, command in payloads_and_commands
    ]

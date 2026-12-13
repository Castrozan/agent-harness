import json
import sys
from pathlib import Path

import pytest

SKILL_DIRECTORY = Path(__file__).resolve().parents[2]

sys.path.insert(0, str(SKILL_DIRECTORY / "scripts" / "transcript_token_analysis"))
sys.path.insert(0, str(SKILL_DIRECTORY / "scripts" / "session_latency"))


def write_latency_rows(path: Path, rows: list[dict]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n")
    return path


@pytest.fixture
def latency_write_jsonl():
    return write_latency_rows


@pytest.fixture
def latency_claude_session_path(tmp_path: Path) -> Path:
    tool_use_block = {
        "type": "tool_use",
        "id": "toolu_1",
        "name": "Bash",
        "input": {
            "command": 'S=/tmp/scratch; L=$(ls -t "$S" | head -1)\ncd /repo && git status'
        },
    }
    return write_latency_rows(
        tmp_path / ".claude" / "projects" / "demo" / "session.jsonl",
        [
            {
                "type": "api-request",
                "timestamp": "2026-01-01T00:00:00.000Z",
                "uuid": "uuid-api",
            },
            {
                "type": "assistant",
                "timestamp": "2026-01-01T00:00:05.000Z",
                "uuid": "uuid-assistant",
                "requestId": "request-1",
                "thinkingDurationMs": 2000,
                "toolInputStreamMs": 500,
                "message": {
                    "id": "message-1",
                    "model": "claude-test",
                    "usage": {"output_tokens": 40},
                    "content": [tool_use_block],
                },
            },
            {
                "type": "user",
                "timestamp": "2026-01-01T00:00:07.000Z",
                "uuid": "uuid-user",
                "message": {
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": "toolu_1",
                            "content": "clean",
                        }
                    ]
                },
            },
        ],
    )


@pytest.fixture
def latency_codex_rollout_path(tmp_path: Path) -> Path:
    shell_arguments = json.dumps({"cmd": "ls -la"})
    return write_latency_rows(
        tmp_path / ".codex" / "sessions" / "2026" / "rollout.jsonl",
        [
            {
                "timestamp": "2026-01-01T00:00:00.000Z",
                "type": "turn_context",
                "payload": {"model": "gpt-test"},
            },
            {
                "timestamp": "2026-01-01T00:00:00.000Z",
                "type": "event_msg",
                "payload": {"type": "task_started"},
            },
            {
                "timestamp": "2026-01-01T00:00:03.000Z",
                "type": "response_item",
                "payload": {
                    "type": "function_call",
                    "name": "exec_command",
                    "call_id": "call_1",
                    "arguments": shell_arguments,
                },
            },
            {
                "timestamp": "2026-01-01T00:00:05.000Z",
                "type": "response_item",
                "payload": {
                    "type": "function_call_output",
                    "call_id": "call_1",
                    "output": "Chunk ID: 1\nWall time: 2.0 seconds\nexit 0",
                },
            },
            {
                "timestamp": "2026-01-01T00:00:06.000Z",
                "type": "response_item",
                "payload": {
                    "type": "message",
                    "role": "assistant",
                    "content": [],
                },
            },
        ],
    )

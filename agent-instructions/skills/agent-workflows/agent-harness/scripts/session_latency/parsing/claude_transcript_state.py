from dataclasses import dataclass, field

from parsing.claude_model_requests import RequestBlocks
from parsing.jsonl_rows import JsonRow
from parsing.session_timeline import ToolCall


@dataclass(frozen=True)
class PendingToolCall:
    start: float
    name: str | None
    command: str | None
    run_in_background: bool
    input_size: int


@dataclass
class TranscriptState:
    is_sidechain: bool
    pending_tool_calls: dict[str, PendingToolCall] = field(default_factory=dict)
    finished_tool_calls: list[ToolCall] = field(default_factory=list)
    requests: dict[str | None, RequestBlocks] = field(default_factory=dict)
    api_request_starts: list[float] = field(default_factory=list)
    prompt_times: list[float] = field(default_factory=list)
    seen_uuids: set[str] = field(default_factory=set)
    cost_row: JsonRow | None = None

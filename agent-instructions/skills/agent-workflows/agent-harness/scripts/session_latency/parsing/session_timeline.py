from dataclasses import dataclass

CLAUDE_HARNESS = "claude"
CODEX_HARNESS = "codex"


@dataclass(frozen=True)
class ToolCall:
    name: str | None
    command: str | None
    start: float
    end: float
    run_in_background: bool
    permission_source: str | None
    is_error: bool
    result_size: int
    input_size: int

    @property
    def duration(self) -> float:
        return self.end - self.start


@dataclass(frozen=True)
class ModelRequest:
    start: float
    end: float
    thinking_seconds: float
    tool_input_streaming_seconds: float
    time_to_first_block: float | None
    start_recorded: bool
    output_tokens: int
    model: str | None
    tool_use_count: int
    first_block_time: float

    @property
    def duration(self) -> float:
        return self.end - self.start


@dataclass(frozen=True)
class CodexModelItem:
    start: float
    end: float
    kind: str | None
    model: str | None

    @property
    def duration(self) -> float:
        return self.end - self.start


@dataclass(frozen=True)
class CostState:
    total_api_duration_milliseconds: float | None
    total_tool_duration_milliseconds: float | None
    total_duration_milliseconds: float | None


@dataclass(frozen=True)
class WallTimeSample:
    derived_seconds: float
    reported_seconds: float


@dataclass(frozen=True)
class SessionTimeline:
    harness: str
    path: str
    is_sidechain: bool
    model_requests: tuple[ModelRequest, ...]
    codex_model_items: tuple[CodexModelItem, ...]
    tool_calls: tuple[ToolCall, ...]
    prompt_times: tuple[float, ...]
    api_request_starts: tuple[float, ...]
    cost: CostState | None
    wall_time_samples: tuple[WallTimeSample, ...]

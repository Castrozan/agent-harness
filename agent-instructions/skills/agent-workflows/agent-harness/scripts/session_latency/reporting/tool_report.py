from collections import defaultdict
from dataclasses import dataclass

from parsing.command_signature import command_signature
from reporting.report_formatting import (
    DURATION_STATISTICS_HEADER,
    hours_text,
    markdown_table,
    percentile,
    statistics_row,
)
from parsing.session_timeline import SessionTimeline, ToolCall

TOOL_TABLE_LIMIT = 14
SHELL_SIGNATURE_TABLE_LIMIT = 30
FREQUENT_SIGNATURE_TABLE_LIMIT = 20
SECONDS_PER_MINUTE = 60


@dataclass(frozen=True)
class LatencyBucket:
    label: str
    lower_seconds: float
    upper_seconds: float

    def contains(self, duration: float) -> bool:
        return self.lower_seconds <= duration < self.upper_seconds


LATENCY_BUCKETS = (
    LatencyBucket("<1s", 0, 1),
    LatencyBucket("1-10s", 1, 10),
    LatencyBucket("10-60s", 10, 60),
    LatencyBucket(">60s", 60, 1e12),
)


def tool_report(timelines: list[SessionTimeline]) -> list[str]:
    tool_calls = [call for timeline in timelines for call in timeline.tool_calls]
    shell_calls = [call for call in tool_calls if call.command]
    return [
        f"\ntool calls: {len(tool_calls)}\n",
        tool_table(tool_calls),
        "",
        latency_bucket_table(tool_calls),
        *shell_report(shell_calls),
    ]


def tool_table(tool_calls: list[ToolCall]) -> str:
    durations_by_name: dict[str | None, list[float]] = defaultdict(list)
    for call in tool_calls:
        durations_by_name[call.name].append(call.duration)
    total = sum(call.duration for call in tool_calls) or 1
    return markdown_table(
        ["tool", *DURATION_STATISTICS_HEADER],
        [
            statistics_row(name, durations, total)
            for name, durations in longest_first(durations_by_name)[:TOOL_TABLE_LIMIT]
        ],
    )


def longest_first(
    durations_by_key: dict[str | None, list[float]],
) -> list[tuple[str | None, list[float]]]:
    return sorted(durations_by_key.items(), key=lambda item: -sum(item[1]))


def latency_bucket_table(tool_calls: list[ToolCall]) -> str:
    durations = [call.duration for call in tool_calls]
    total = sum(durations) or 1
    rows = []
    for bucket in LATENCY_BUCKETS:
        members = [duration for duration in durations if bucket.contains(duration)]
        rows.append(
            [
                bucket.label,
                f"{100 * len(members) / max(1, len(durations)):.1f}%",
                f"{100 * sum(members) / total:.1f}%",
            ]
        )
    return markdown_table(
        ["tool latency bucket", "share of calls", "share of tool time"], rows
    )


def shell_report(shell_calls: list[ToolCall]) -> list[str]:
    total = sum(call.duration for call in shell_calls) or 1
    durations_by_signature: dict[str | None, list[float]] = defaultdict(list)
    for call in shell_calls:
        durations_by_signature[command_signature(call.command)].append(call.duration)
    background_count = sum(1 for call in shell_calls if call.run_in_background)
    longest = longest_first(durations_by_signature)[:SHELL_SIGNATURE_TABLE_LIMIT]
    most_frequent = sorted(
        durations_by_signature.items(), key=lambda item: -len(item[1])
    )[:FREQUENT_SIGNATURE_TABLE_LIMIT]
    return [
        f"\nshell commands: {len(shell_calls)}, {hours_text(total)}; "
        f"background-launched: {background_count}\n",
        markdown_table(
            ["shell command (first program)", *DURATION_STATISTICS_HEADER],
            [statistics_row(name, durations, total) for name, durations in longest],
        ),
        "\nmost frequent shell commands and their floor:\n",
        markdown_table(
            ["shell command", "calls", "p10 s", "p50 s", "total"],
            [
                [
                    name,
                    len(durations),
                    f"{percentile(durations, 0.1):.2f}",
                    f"{percentile(durations, 0.5):.2f}",
                    f"{sum(durations) / SECONDS_PER_MINUTE:.0f}m",
                ]
                for name, durations in most_frequent
            ],
        ),
    ]

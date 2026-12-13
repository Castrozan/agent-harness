from collections.abc import Sequence

SECONDS_PER_HOUR = 3600
NO_SESSIONS_LINE = "no sessions"
DURATION_STATISTICS_HEADER = [
    "calls",
    "time",
    "share",
    "p50 s",
    "p90 s",
    "p99 s",
    "max s",
]


def percentile(values: Sequence[float], quantile: float) -> float:
    if not values:
        return 0
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(quantile * len(ordered)))]


def hours_text(seconds: float, decimals: int = 1) -> str:
    return f"{seconds / SECONDS_PER_HOUR:.{decimals}f}h"


def share_text(part: float, whole: float) -> str:
    return f"{100 * part / whole:.1f}%"


def markdown_table(header: Sequence[str], rows: Sequence[Sequence[object]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines.extend("| " + " | ".join(str(cell) for cell in row) + " |" for row in rows)
    return "\n".join(lines)


def statistics_row(
    name: object, durations: Sequence[float], total_duration: float
) -> list[object]:
    return [
        name,
        len(durations),
        hours_text(sum(durations)),
        share_text(sum(durations), total_duration),
        f"{percentile(durations, 0.5):.2f}",
        f"{percentile(durations, 0.9):.1f}",
        f"{percentile(durations, 0.99):.0f}",
        f"{max(durations):.0f}",
    ]

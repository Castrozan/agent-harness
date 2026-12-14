from dataclasses import dataclass
from itertools import pairwise

from reporting.report_formatting import (
    NO_SESSIONS_LINE,
    hours_text,
    markdown_table,
    share_text,
)
from parsing.session_timeline import SessionTimeline
from parsing.time_intervals import Interval, subtract, total_length, union_of

DELEGATING_TOOL_NAMES = ("Agent", "Task", "Workflow")
MAXIMUM_HARNESS_GAP_SECONDS = 30
PROMPT_GRACE_SECONDS = 0.5


@dataclass(frozen=True)
class WallClockBuckets:
    model: float
    tool: float
    harness_gap: float
    delegation: float
    human_or_idle: float

    def __add__(self, other: "WallClockBuckets") -> "WallClockBuckets":
        return WallClockBuckets(
            model=self.model + other.model,
            tool=self.tool + other.tool,
            harness_gap=self.harness_gap + other.harness_gap,
            delegation=self.delegation + other.delegation,
            human_or_idle=self.human_or_idle + other.human_or_idle,
        )

    @property
    def active(self) -> float:
        return self.model + self.tool + self.harness_gap


@dataclass(frozen=True)
class SessionActivity:
    model: list[Interval]
    tool: list[Interval]
    harness_gap: list[Interval]
    delegation: list[Interval]
    human_or_idle: list[Interval]


BUCKET_NAMES = ("model", "tool", "harness_gap", "delegation", "human_or_idle")
EMPTY_BUCKETS = WallClockBuckets(0, 0, 0, 0, 0)


def session_activity(timeline: SessionTimeline) -> SessionActivity:
    model = union_of(model_intervals(timeline))
    tool = subtract(union_of(foreground_tool_intervals(timeline)), model)
    delegation = subtract(union_of(delegating_tool_intervals(timeline)), model)
    harness_gap, human_or_idle = classified_gaps(union_of(model + tool), timeline)
    return SessionActivity(model, tool, harness_gap, delegation, human_or_idle)


def session_buckets(timeline: SessionTimeline) -> WallClockBuckets:
    activity = session_activity(timeline)
    return WallClockBuckets(
        **{name: total_length(getattr(activity, name)) for name in BUCKET_NAMES}
    )


def foreground_tool_intervals(timeline: SessionTimeline) -> list[Interval]:
    return [
        Interval(call.start, call.end)
        for call in timeline.tool_calls
        if call.end > call.start
    ]


def delegating_tool_intervals(timeline: SessionTimeline) -> list[Interval]:
    return [
        Interval(call.start, call.end)
        for call in timeline.tool_calls
        if call.name in DELEGATING_TOOL_NAMES and call.end > call.start
    ]


def model_intervals(timeline: SessionTimeline) -> list[Interval]:
    activities = [*timeline.model_requests, *timeline.codex_model_items]
    return [
        Interval(activity.start, activity.end)
        for activity in activities
        if activity.end > activity.start
    ]


def classified_gaps(
    busy: list[Interval], timeline: SessionTimeline
) -> tuple[list[Interval], list[Interval]]:
    harness_gap: list[Interval] = []
    human_or_idle: list[Interval] = []
    for earlier, later in pairwise(busy):
        gap = Interval(earlier.end, later.start)
        prompted = any(
            gap.start < prompt_time <= gap.end + PROMPT_GRACE_SECONDS
            for prompt_time in timeline.prompt_times
        )
        if prompted or gap.end - gap.start > MAXIMUM_HARNESS_GAP_SECONDS:
            human_or_idle.append(gap)
        else:
            harness_gap.append(gap)
    return harness_gap, human_or_idle


def wall_clock_table(main_timelines: list[SessionTimeline]) -> str:
    buckets = sum(
        (session_buckets(timeline) for timeline in main_timelines), EMPTY_BUCKETS
    )
    active = buckets.active
    if not active:
        return NO_SESSIONS_LINE
    rows = [
        [name, hours_text(seconds), share_text(seconds, active)]
        for name, seconds in (
            ("model", buckets.model),
            ("tool", buckets.tool),
            ("harness_gap", buckets.harness_gap),
            ("(of tool: subagent/workflow waits)", buckets.delegation),
        )
    ]
    rows.append(["human_or_idle (excluded)", hours_text(buckets.human_or_idle), "-"])
    return markdown_table(
        ["wall-clock bucket (main sessions)", "time", "share of active"], rows
    )

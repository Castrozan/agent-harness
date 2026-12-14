from reporting.claude_model_report import claude_model_report
from reporting.codex_model_report import codex_model_report
from reporting.daily_trend_report import daily_trend_days, daily_trend_table
from parsing.session_timeline import CLAUDE_HARNESS, CODEX_HARNESS, SessionTimeline
from reporting.report_formatting import NO_SESSIONS_LINE
from reporting.tool_report import tool_report
from reporting.wall_clock_report import wall_clock_table

REPORTED_HARNESSES = (CLAUDE_HARNESS, CODEX_HARNESS)


def build_report(timelines: list[SessionTimeline]) -> str:
    sections: list[str] = []
    for harness in REPORTED_HARNESSES:
        sections.extend(harness_report(harness, timelines))
    return "\n".join(sections)


def build_daily_trend(timelines: list[SessionTimeline], earliest_day: str) -> str:
    sections: list[str] = []
    for harness in REPORTED_HARNESSES:
        sections.append(f"\n## {harness}: share of active time by day\n")
        sections.append(
            daily_trend_table(main_timelines_for(harness, timelines), earliest_day)
        )
    return "\n".join(sections)


def build_daily_trend_harnesses(
    timelines: list[SessionTimeline], earliest_day: str
) -> list[dict[str, object]]:
    return [
        {
            "harness": harness,
            "days": daily_trend_days(
                main_timelines_for(harness, timelines), earliest_day
            ),
        }
        for harness in REPORTED_HARNESSES
    ]


def main_timelines_for(
    harness: str, timelines: list[SessionTimeline]
) -> list[SessionTimeline]:
    return [
        timeline
        for timeline in timelines_for_harness(harness, timelines)
        if not timeline.is_sidechain
    ]


def harness_report(harness: str, timelines: list[SessionTimeline]) -> list[str]:
    harness_timelines = timelines_for_harness(harness, timelines)
    main_timelines = [
        timeline for timeline in harness_timelines if not timeline.is_sidechain
    ]
    heading = harness_heading(harness, len(main_timelines), len(harness_timelines))
    if not harness_timelines:
        return [heading, NO_SESSIONS_LINE]
    return [
        heading,
        wall_clock_table(main_timelines),
        *model_report(harness, harness_timelines, main_timelines),
        *tool_report(harness_timelines),
    ]


def timelines_for_harness(
    harness: str, timelines: list[SessionTimeline]
) -> list[SessionTimeline]:
    return [timeline for timeline in timelines if timeline.harness == harness]


def harness_heading(harness: str, main_count: int, transcript_count: int) -> str:
    return (
        f"\n## {harness}: {main_count} sessions, "
        f"{transcript_count - main_count} subagent transcripts\n"
    )


def model_report(
    harness: str,
    harness_timelines: list[SessionTimeline],
    main_timelines: list[SessionTimeline],
) -> list[str]:
    if harness == CLAUDE_HARNESS:
        return claude_model_report(harness_timelines, main_timelines)
    return codex_model_report(harness_timelines)

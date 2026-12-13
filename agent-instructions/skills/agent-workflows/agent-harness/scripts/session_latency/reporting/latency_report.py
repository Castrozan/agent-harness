from reporting.claude_model_report import claude_model_report
from reporting.codex_model_report import codex_model_report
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


def harness_report(harness: str, timelines: list[SessionTimeline]) -> list[str]:
    harness_timelines = [
        timeline for timeline in timelines if timeline.harness == harness
    ]
    main_timelines = [
        timeline for timeline in harness_timelines if not timeline.is_sidechain
    ]
    subagent_count = len(harness_timelines) - len(main_timelines)
    heading = (
        f"\n## {harness}: {len(main_timelines)} sessions, "
        f"{subagent_count} subagent transcripts\n"
    )
    if not harness_timelines:
        return [heading, NO_SESSIONS_LINE]
    return [
        heading,
        wall_clock_table(main_timelines),
        *model_report(harness, harness_timelines, main_timelines),
        *tool_report(harness_timelines),
    ]


def model_report(
    harness: str,
    harness_timelines: list[SessionTimeline],
    main_timelines: list[SessionTimeline],
) -> list[str]:
    if harness == CLAUDE_HARNESS:
        return claude_model_report(harness_timelines, main_timelines)
    return codex_model_report(harness_timelines)

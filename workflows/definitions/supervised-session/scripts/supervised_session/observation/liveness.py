from supervised_session.observation.activity import (
    RUNNING,
    STATE_MARKS,
    StepActivity,
)
from supervised_session.observation.redaction import format_duration

ACTIVE_SECONDS = 120
QUIET_SECONDS = 600
ACTIVE = "ACTIVE"


def liveness(
    silence: float, longest_earlier_gap: float, owner_alive: bool | None
) -> str:
    if owner_alive is False:
        return "STALLED: the process that owns this run is gone"
    if silence < ACTIVE_SECONDS:
        return ACTIVE
    compared = (
        f"longest earlier silence in this step {format_duration(longest_earlier_gap)}"
    )
    if silence < QUIET_SECONDS:
        return (
            f"QUIET {format_duration(silence)}: models think without emitting events;"
            f" {compared}"
        )
    return (
        f"SILENT {format_duration(silence)}: no event for over ten minutes; {compared}"
    )


def step_summary(activity: StepActivity) -> str:
    cost = "" if activity.cost is None else f" · ${activity.cost:.2f}"
    action = f" · last: {activity.last_action}" if activity.last_action else ""
    return (
        f"{activity.step} {STATE_MARKS[activity.state]}"
        f" {activity.tool_calls} tool calls{cost}{action}"
    )


def activity_line(
    activity: StepActivity, now: float, run_is_live: bool, owner_alive: bool | None
) -> str:
    line = step_summary(activity)
    if activity.state != RUNNING:
        return line
    if not run_is_live:
        return f"{line} · interrupted when the run ended"
    silence = now - activity.last_event_at
    verdict = liveness(silence, activity.longest_gap, owner_alive)
    aged = f"{line} · {format_duration(silence)} ago"
    return aged if verdict == ACTIVE else f"{aged} · {verdict}"

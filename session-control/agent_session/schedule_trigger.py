from __future__ import annotations

import itertools
from datetime import datetime, timedelta

CRON_FIELDS = (
    ("Minute", 0, 59),
    ("Hour", 0, 23),
    ("Day", 1, 31),
    ("Month", 1, 12),
    ("Weekday", 0, 7),
)
WEEKDAY_NAMES = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")


class ScheduleRefused(Exception):
    pass


def moment_from(text: str, now: datetime) -> datetime:
    try:
        if len(text) <= 5:
            clock = datetime.strptime(text, "%H:%M")
            moment = now.replace(
                hour=clock.hour, minute=clock.minute, second=0, microsecond=0
            )
            return moment if moment > now else moment + timedelta(days=1)
        if ":" not in text:
            raise ValueError
        moment = datetime.fromisoformat(text)
    except ValueError:
        raise ScheduleRefused(
            f"'{text}' is not a time: write 03:00 or '2027-01-01 03:00'"
        ) from None
    if moment.tzinfo is not None:
        moment = moment.astimezone().replace(tzinfo=None)
    moment = moment.replace(second=0, microsecond=0)
    if moment <= now:
        raise ScheduleRefused(f"{moment:%Y-%m-%d %H:%M} has already passed")
    return moment


def _cron_values(text: str, lowest: int, highest: int) -> list[int] | None:
    if text == "*":
        return None
    values = set()
    for part in text.split(","):
        span, slash, step_text = part.partition("/")
        step = int(step_text) if slash else 1
        if span == "*":
            first, last = lowest, highest
        else:
            first_text, dash, last_text = span.partition("-")
            first = int(first_text)
            last = int(last_text) if dash else highest if slash else first
        if step < 1 or not lowest <= first <= last <= highest:
            raise ValueError
        values.update(range(first, last + 1, step))
    return sorted(values)


def cron_fields(expression: str) -> dict[str, list[int] | None]:
    words = expression.split()
    try:
        fields = {
            name: _cron_values(word, lowest, highest)
            for word, (name, lowest, highest) in zip(words, CRON_FIELDS, strict=True)
        }
    except ValueError:
        raise ScheduleRefused(
            f"'{expression}' is not a cron expression of five number fields, "
            "such as '0 3 * * 1-5'"
        ) from None
    if fields["Day"] and fields["Weekday"]:
        raise ScheduleRefused("give a day of the month or a weekday, not both")
    if fields["Weekday"]:
        fields["Weekday"] = sorted({day % 7 for day in fields["Weekday"]})
    return fields


def launchd_calendar(trigger: dict) -> list[dict[str, int]]:
    if trigger["kind"] == "at":
        moment = datetime.fromisoformat(trigger["value"])
        return [
            {
                "Month": moment.month,
                "Day": moment.day,
                "Hour": moment.hour,
                "Minute": moment.minute,
            }
        ]
    limited = {
        name: values
        for name, values in cron_fields(trigger["value"]).items()
        if values is not None
    }
    return [
        dict(zip(limited, combination))
        for combination in itertools.product(*limited.values())
    ]


def systemd_calendar(trigger: dict) -> str:
    if trigger["kind"] == "at":
        return f"{datetime.fromisoformat(trigger['value']):%Y-%m-%d %H:%M:00}"
    fields = cron_fields(trigger["value"])
    listed = {
        name: "*" if values is None else ",".join(map(str, values))
        for name, values in fields.items()
    }
    weekdays = ",".join(WEEKDAY_NAMES[day] for day in fields["Weekday"] or [])
    date_and_time = (
        f"*-{listed['Month']}-{listed['Day']} {listed['Hour']}:{listed['Minute']}:00"
    )
    return f"{weekdays} {date_and_time}".strip()


def described(trigger: dict) -> str:
    if trigger["kind"] == "at":
        return f"at {datetime.fromisoformat(trigger['value']):%Y-%m-%d %H:%M}"
    if trigger["kind"] == "cron":
        return f"on cron '{trigger['value']}'"
    return f"when this ends: {trigger['value']}"

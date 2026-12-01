from datetime import datetime

from supervised_session.observation.redaction import clip, format_duration, one_line

INPUT_VALUE_LIMIT = 100


def row_time(row: dict) -> float:
    return datetime.fromisoformat(row["ts"].replace("Z", "+00:00")).timestamp()


def event_of(row: dict) -> dict:
    event = row.get("event")
    return event if isinstance(event, dict) else {}


def compact_input(raw_input: object) -> str:
    if not isinstance(raw_input, dict):
        return "" if raw_input is None else str(raw_input)
    return " ".join(
        f"{key}={clip(' '.join(str(value).split()), INPUT_VALUE_LIMIT)}"
        for key, value in raw_input.items()
    )


def render_tool_result(event: dict) -> str:
    exit_code = event.get("exitCode")
    exit_text = "" if exit_code is None else f" exit {exit_code}"
    output = event.get("output") or ""
    return f"  → {event.get('status', '')}{exit_text}" + (
        f": {output}" if output else ""
    )


def render_node_complete(row: dict) -> str:
    duration = row.get("duration_ms")
    took = "" if duration is None else f" in {format_duration(duration / 1000)}"
    cost = row.get("cost_usd")
    spent = "" if cost is None else f" · ${cost:.2f}"
    return f"completed{took}{spent}"


EVENT_RENDERERS = {
    "tool_call": lambda event: (
        f"{event.get('name', 'tool')} {compact_input(event.get('rawInput'))}"
    ),
    "tool_call_update": render_tool_result,
    "agent_message_chunk": lambda event: f"says: {event.get('text', '')}",
    "agent_thought_chunk": lambda event: f"thinks: {event.get('text', '')}",
    "warning": lambda event: (
        f"warning {event.get('code', '')}: {event.get('message', '')}"
    ),
    "subtask": lambda event: (
        f"subtask {event.get('status', '')}: {event.get('description', '')}"
    ),
}
ROW_RENDERERS = {
    "provider_event": lambda row: EVENT_RENDERERS.get(
        event_of(row).get("type"), lambda event: ""
    )(event_of(row)),
    "exec_output": lambda row: (
        f"exit {row.get('exit_code')}: {row.get('stdout_tail') or ''}"
    ),
    "node_start": lambda row: "started",
    "node_complete": render_node_complete,
    "node_error": lambda row: f"failed: {row.get('error') or row.get('content') or ''}",
    "workflow_error": lambda row: (
        f"run failed: {row.get('error') or row.get('content') or ''}"
    ),
}


def render_row(row: dict) -> str:
    renderer = ROW_RENDERERS.get(row.get("type"))
    if renderer is None:
        return ""
    rendered = one_line(renderer(row))
    return rendered if rendered.strip() else ""


def render_event_lines(rows: list[dict], limit: int) -> list[str]:
    rendered = [(row, render_row(row)) for row in rows]
    meaningful = [(row, text) for row, text in rendered if text]
    return [
        f"  {datetime.fromtimestamp(row_time(row)).strftime('%H:%M:%S')} {text}"
        for row, text in meaningful[-limit:]
    ]

from datetime import UTC, datetime

START = 1_800_000_000.0


def stamp(seconds):
    moment = datetime.fromtimestamp(START + seconds, UTC)
    return moment.isoformat().replace("+00:00", "Z")


def row(seconds, row_type, step, **fields):
    return {"ts": stamp(seconds), "type": row_type, "step": step} | fields


def event(seconds, step, event_type, **fields):
    return row(seconds, "provider_event", step, event={"type": event_type} | fields)


def tool_call(seconds, step, call_id, name="Read", **raw_input):
    return event(
        seconds, step, "tool_call", name=name, toolCallId=call_id, rawInput=raw_input
    )


def twice_run_worker_rows():
    return [
        row(0, "node_start", "work_1"),
        tool_call(1, "laps.work_1", "a", file_path="old.py"),
        event(2, "laps.work_1", "tool_call_update", toolCallId="a", status="completed"),
        row(3, "node_complete", "work_1", cost_usd=0.25),
        row(4, "node_complete", "laps-iteration-1"),
        row(10, "node_start", "work_1"),
        tool_call(11, "laps.work_1", "b", file_path="new.py"),
        event(
            12, "laps.work_1", "tool_call_update", toolCallId="b", status="completed"
        ),
        event(13, "laps.work_1", "heartbeat"),
        tool_call(50, "laps.work_1", "c", name="Bash", command="pytest -q"),
    ]

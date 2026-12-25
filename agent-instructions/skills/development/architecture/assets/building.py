from terminal_drawing import Drawing

drawing = Drawing()

for column, source, action, part, job, verb, color in (
    (
        0,
        "You",
        "on Discord",
        "Discord bridge",
        "one message at a time",
        "starts",
        "pink",
    ),
    (
        42,
        "Other agents",
        "send a task",
        "A2A server",
        "finds the right window",
        "types it in",
        "blue",
    ),
    (
        84,
        "The clock",
        "on schedule",
        "Heartbeat",
        "only when the agent is idle",
        "wakes it",
        "yellow",
    ),
):
    drawing.source(column + 3, 0, source, action, color)
    drawing.vertical_arrow(column + 18, 1, 3, color)
    drawing.box(column, 4, 38, 5, part, ["", job], color)
    drawing.vertical_arrow(column + 18, 8, 10, color, verb)

drawing.box(0, 11, 38, 7, "ONE-OFF TURN", ["", "answers you, then ends"], "orange")
drawing.box(
    42,
    11,
    80,
    7,
    "AGENT",
    ["", "Claude, Codex or OpenCode, living in its own window"],
    "orange",
    heavy=True,
)

drawing.box(0, 19, 38, 5, "Supervisor", ["", "checks every 10s"], "green")
drawing.box(
    42, 19, 80, 5, "Wrapper", ["", "watches for a crash or a frozen screen"], "green"
)
drawing.horizontal_arrow(37, 41, 21, "green")
drawing.vertical_arrow(81, 19, 18, "green", "starts it, and starts it again")

drawing.show()

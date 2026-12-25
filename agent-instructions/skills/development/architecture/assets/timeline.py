from terminal_drawing import Drawing

drawing = Drawing()

drawing.time_axis(20, 118, 0, "ONE AGENT, OVER TIME")

drawing.source(0, 3, "Other agents", "send a task", "blue")
drawing.box((26, 2, 24, 4), "A2A server", ["types a task in"], "blue")
drawing.vertical_arrow(28, 5, 12, "blue")

drawing.source(0, 8, "The clock", "on schedule", "yellow")
drawing.box((32, 7, 18, 4), "agent is busy", ["skipped"], "faint")
drawing.box((60, 7, 18, 4), "agent is idle", ["wakes it"], "yellow")
drawing.box((88, 7, 18, 4), "agent is stuck", ["skipped"], "faint")
drawing.vertical_arrow(62, 10, 12, "yellow")

drawing.source(0, 14, "AGENT", "on its screen", "orange")
for start, end, state, color, heavy in (
    (20, 28, "idle", "faint", False),
    (28, 50, "WORKING", "orange", True),
    (50, 62, "idle", "faint", False),
    (62, 73, "WORKING", "orange", True),
    (73, 97, "FROZEN", "red", True),
    (97, 109, "restarts", "green", False),
    (109, 118, "idle", "faint", False),
):
    drawing.box((start, 13, end - start, 5), state, [], color, heavy)

drawing.source(0, 19, "Wrapper", "looks every 30s", "green")
drawing.ticks((21, 119), 19, 10, "green", alerts=(86, 96))
drawing.vertical_arrow(96, 19, 18, "red")
drawing.text(74, 21, "frozen on two looks in a row,", "red", bold=True)
drawing.text(74, 22, "so it closes the agent and starts it again")

drawing.show()

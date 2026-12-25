from terminal_canvas import BLANK, Canvas, DrawingError

LIGHT_BORDER = "╭─╮│╰╯"
HEAVY_BORDER = "┏━┓┃┗┛"
HORIZONTAL_BORDERS = "─━"
VERTICAL_BORDERS = "│┃"


class Drawing(Canvas):
    def source(self, column, row, name, action, color):
        self.text(column, row, f"● {name}", color, bold=True)
        self.text(column + 2, row + 1, action, "soft")

    def box(
        self, column, row, width, height, title, lines=(), color="blue", heavy=False
    ):
        top_left, horizontal, top_right, vertical, bottom_left, bottom_right = (
            HEAVY_BORDER if heavy else LIGHT_BORDER
        )
        contents = [(title, "muted" if color == "faint" else color, True)]
        contents += [
            (line, "muted" if color == "faint" else "text", False) for line in lines
        ]
        if len(contents) > height - 2:
            raise DrawingError(
                f"box {title!r} needs height {len(contents) + 2} or more"
            )
        padding = 2 if width >= 30 else 1
        for words, _, _ in contents:
            if len(words) > width - 2 - padding:
                raise DrawingError(
                    f"{words!r} needs a box {len(words) + 2 + padding} wide or more"
                )
        self.text(column, row, top_left + horizontal * (width - 2) + top_right, color)
        for inner_row in range(row + 1, row + height - 1):
            self._place(column, inner_row, vertical, color)
            self._place(column + width - 1, inner_row, vertical, color)
            for inner_column in range(column + 1, column + width - 1):
                self._require_empty(inner_column, inner_row)
        self.text(
            column,
            row + height - 1,
            bottom_left + horizontal * (width - 2) + bottom_right,
            color,
        )
        first_row = row + 1 + (height - 2 - len(contents)) // 2
        for offset, (words, words_color, bold) in enumerate(contents):
            self.text(
                column + 1 + padding, first_row + offset, words, words_color, bold
            )

    def vertical_arrow(self, column, start_row, end_row, color, label=""):
        step = 1 if end_row > start_row else -1
        self._leave_border(
            column, start_row, HORIZONTAL_BORDERS, "┬" if step == 1 else "┴"
        )
        for row in range(start_row + step, end_row, step):
            self._place(column, row, "│", color)
        self._place(column, end_row, "▼" if step == 1 else "▲", color)
        if label:
            self.text(column + 2, start_row + step, label, color)

    def horizontal_arrow(self, start_column, end_column, row, color, label=""):
        step = 1 if end_column > start_column else -1
        self._leave_border(
            start_column, row, VERTICAL_BORDERS, "├" if step == 1 else "┤"
        )
        for column in range(start_column + step, end_column, step):
            self._place(column, row, "─", color)
        self._place(end_column, row, "▶" if step == 1 else "◀", color)
        if label:
            if len(label) > abs(end_column - start_column) - 1:
                raise DrawingError(f"arrow is too short for its label {label!r}")
            self.text(min(start_column, end_column) + 1, row - 1, label, color)

    def time_axis(self, start_column, end_column, row, title):
        self.text(start_column, row, title, "muted", bold=True)
        line_start = start_column + len(title) + 2
        self.text(line_start, row, "─" * (end_column - line_start) + "▶", "muted")

    def ticks(self, start_column, end_column, row, every, color, alerts=()):
        for column in range(start_column, end_column):
            on_tick = (column - start_column) % every == every // 2
            if on_tick:
                self._place(column, row, "●", "red" if column in alerts else color)
            else:
                self._place(column, row, "─", "faint")
        for column in alerts:
            if self.cells.get((column, row), BLANK)[0] != "●":
                raise DrawingError(f"no tick at column {column}")

    def _leave_border(self, column, row, borders, junction):
        character, color, bold = self.cells.get((column, row), BLANK)
        if character in " ●":
            return
        if character not in borders:
            raise DrawingError(
                f"arrow must start on a box border, found {character!r} "
                f"at column {column}, row {row}"
            )
        self.cells[column, row] = (junction, color, bold)

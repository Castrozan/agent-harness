from terminal_canvas import BLANK, Canvas, DrawingError

LIGHT_BORDER = "╭─╮│╰╯"
HEAVY_BORDER = "┏━┓┃┗┛"
HORIZONTAL_BORDERS = "─━"
VERTICAL_BORDERS = "│┃"

VERTICAL_ARROW_ENDS = {1: ("┬", "▼"), -1: ("┴", "▲")}
HORIZONTAL_ARROW_ENDS = {1: ("├", "▶"), -1: ("┤", "◀")}


def _direction(start, end):
    return 1 if end > start else -1


def _box_contents(title, lines, color):
    if color == "faint":
        return [(title, "muted", True), *((line, "muted", False) for line in lines)]
    return [(title, color, True), *((line, "text", False) for line in lines)]


def _box_padding(width):
    return 2 if width >= 30 else 1


def _require_contents_fit(title, contents, width, height):
    if len(contents) > height - 2:
        raise DrawingError(f"box {title!r} needs height {len(contents) + 2} or more")
    padding = _box_padding(width)
    for words, _, _ in contents:
        if len(words) > width - 2 - padding:
            raise DrawingError(
                f"{words!r} needs a box {len(words) + 2 + padding} wide or more"
            )


class Drawing(Canvas):
    def source(self, column, row, name, action, color):
        self.text(column, row, f"● {name}", color, bold=True)
        self.text(column + 2, row + 1, action, "soft")

    def box(self, area, title, lines=(), color="blue", heavy=False):
        column, row, width, height = area
        contents = _box_contents(title, lines, color)
        _require_contents_fit(title, contents, width, height)
        self._draw_border(area, color, HEAVY_BORDER if heavy else LIGHT_BORDER)
        first_row = row + 1 + (height - 2 - len(contents)) // 2
        for offset, content in enumerate(contents):
            self.text(column + 1 + _box_padding(width), first_row + offset, *content)

    def _draw_border(self, area, color, border):
        column, row, width, height = area
        top_left, horizontal, top_right, vertical, bottom_left, bottom_right = border
        edge = horizontal * (width - 2)
        self.text(column, row, top_left + edge + top_right, color)
        for inner_row in range(row + 1, row + height - 1):
            self._place(column, inner_row, vertical, color)
            self._place(column + width - 1, inner_row, vertical, color)
            for inner_column in range(column + 1, column + width - 1):
                self._require_empty(inner_column, inner_row)
        self.text(column, row + height - 1, bottom_left + edge + bottom_right, color)

    def vertical_arrow(self, column, start_row, end_row, color, label=""):
        step = _direction(start_row, end_row)
        junction, head = VERTICAL_ARROW_ENDS[step]
        self._leave_border(column, start_row, HORIZONTAL_BORDERS, junction)
        for row in range(start_row + step, end_row, step):
            self._place(column, row, "│", color)
        self._place(column, end_row, head, color)
        if label:
            self.text(column + 2, start_row + step, label, color)

    def horizontal_arrow(self, start_column, end_column, row, color, label=""):
        step = _direction(start_column, end_column)
        junction, head = HORIZONTAL_ARROW_ENDS[step]
        self._leave_border(start_column, row, VERTICAL_BORDERS, junction)
        for column in range(start_column + step, end_column, step):
            self._place(column, row, "─", color)
        self._place(end_column, row, head, color)
        if len(label) > abs(end_column - start_column) - 1:
            raise DrawingError(f"arrow is too short for its label {label!r}")
        self.text(min(start_column, end_column) + 1, row - 1, label, color)

    def time_axis(self, start_column, end_column, row, title):
        self.text(start_column, row, title, "muted", bold=True)
        line_start = start_column + len(title) + 2
        self.text(line_start, row, "─" * (end_column - line_start) + "▶", "muted")

    def ticks(self, columns, row, every, color, alerts=()):
        start_column, end_column = columns
        for column in range(start_column, end_column):
            if (column - start_column) % every == every // 2:
                self._place(column, row, "●", "red" if column in alerts else color)
            else:
                self._place(column, row, "─", "faint")
        self._require_ticks(alerts, row)

    def _require_ticks(self, columns, row):
        for column in columns:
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

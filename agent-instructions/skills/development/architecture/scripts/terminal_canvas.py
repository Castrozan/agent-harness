import os

from terminal_width import usable_columns

COLORS = {
    "pink": "#ff87d7",
    "blue": "#5fd7ff",
    "yellow": "#ffd75f",
    "orange": "#ffaf5f",
    "green": "#87e08a",
    "red": "#ff6b6b",
    "text": "#e4e4ee",
    "soft": "#c8c8d8",
    "muted": "#8a8aa3",
    "faint": "#5c5c70",
}
BLANK = (" ", None, False)


class DrawingError(Exception):
    pass


def _style_runs(row):
    runs = []
    for character, *style in row:
        if runs and (character == " " or runs[-1][1] == style):
            runs[-1][0] += character
        else:
            runs.append([character, style])
    return runs


def _tag(words, color, bold):
    color_attribute = f" {color}" if color else ""
    bold_attribute = " b" if bold else ""
    return f"<t{color_attribute}{bold_attribute}>{words}</>"


class Canvas:
    def __init__(self):
        self.cells = {}

    def text(self, column, row, words, color="text", bold=False):
        if "<" in words or ">" in words:
            raise DrawingError(f"angle brackets break the color tags: {words!r}")
        for offset, character in enumerate(words):
            self._place(column + offset, row, character, color, bold)

    def show(self):
        rows = self._rows()
        self._require_width(rows)
        self._require_distinct_rows(rows)
        if os.environ.get("CLAUDECODE"):
            print("\n".join(self._tagged(row) for row in rows))
        else:
            margin = " " * ((usable_columns() - max(map(len, rows))) // 2)
            print("```text")
            print("\n".join(margin + self._plain(row) for row in rows))
            print("```")

    def _place(self, column, row, character, color, bold=False):
        if column < 0 or row < 0:
            raise DrawingError(f"{character!r} falls outside at {column},{row}")
        if character != " ":
            self._require_empty(column, row)
            self.cells[column, row] = (character, COLORS[color], bold)

    def _require_empty(self, column, row):
        if (column, row) in self.cells:
            occupant = self.cells[column, row][0]
            raise DrawingError(f"column {column}, row {row} already holds {occupant!r}")

    def _rows(self):
        height = max(row for _, row in self.cells) + 1
        rows = []
        for row in range(height):
            columns = [column for column, filled in self.cells if filled == row]
            width = max(columns, default=-1) + 1
            rows.append(
                [self.cells.get((column, row), BLANK) for column in range(width)]
            )
        return rows

    def _plain(self, row):
        return "".join(character for character, _, _ in row)

    def _tagged(self, row):
        if not row:
            return "<t> </>"
        return "".join(_tag(words, *style) for words, style in _style_runs(row))

    def _require_width(self, rows):
        widest, available = max(map(len, rows)), usable_columns()
        if widest > available:
            raise DrawingError(f"{widest} columns wide, only {available} fit")

    def _require_distinct_rows(self, rows):
        first_seen = {}
        for number, row in enumerate(rows):
            plain = self._plain(row)
            characters = "".join(plain.split())
            if not characters:
                continue
            earlier_number, earlier = first_seen.setdefault(characters, (number, plain))
            if earlier != plain:
                raise DrawingError(
                    f"rows {earlier_number} and {number} hold only {characters!r} at "
                    "different columns, so Claude Code paints one over the other; "
                    "shorten an arrow or put its label on that row"
                )

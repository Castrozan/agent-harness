from collections.abc import Sequence

from chart_scale import LEFT_MARGIN, RIGHT_MARGIN, TOP_MARGIN
from chart_text import CHARACTER_WIDTH, text_element
from effort_curves import EffortCurve

SERIES_COLORS = (
    "#338ced",
    "#e76624",
    "#00a888",
    "#d28e05",
    "#e24d8b",
    "#0aac23",
    "#9887ef",
    "#eb6263",
)
BRIGHT_COLOR = "#efefef"
CURSOR_MARKER = "▸"
LEGEND_ROW_HEIGHT = 26
LEGEND_INSET = 24
LEGEND_BASELINE_OFFSET = 5
EMPTY_SLOT_OPACITY = 0.35
READOUT_GAP = 34
READOUT_COST_COLUMN = 170
READOUT_SCORE_COLUMN = 226
TAB_GAP = 32
TAB_BASELINE_OFFSET = 38
TAB_UNDERLINE_OFFSET = 6
TAB_UNDERLINE_CHARACTER_WIDTH = 7.4
CENT = 0.01


def legend_left(width: float) -> float:
    return width - RIGHT_MARGIN + LEGEND_INSET


def legend_row_baseline(row: int) -> float:
    return TOP_MARGIN + LEGEND_BASELINE_OFFSET + row * LEGEND_ROW_HEIGHT


def legend_marks(
    curves: Sequence[EffortCurve],
    highlighted_slots: frozenset[int],
    cursor: int | None,
    pinned_slots: frozenset[int],
    width: float,
) -> list[str]:
    left = legend_left(width)
    marks = []
    for slot, curve in enumerate(curves):
        baseline = legend_row_baseline(slot)
        ring = (
            f' stroke="{BRIGHT_COLOR}" stroke-width="2"' if slot in pinned_slots else ""
        )
        name_class = (
            "bright" if not highlighted_slots or slot in highlighted_slots else ""
        )
        entry = (
            f'<circle cx="{left + 26:.1f}" cy="{baseline - 5:.1f}" r="6" '
            f'fill="{SERIES_COLORS[slot]}"{ring}/>'
            + text_element(left + 40, baseline, curve.model, name_class)
        )
        if not curve.points:
            entry = f'<g opacity="{EMPTY_SLOT_OPACITY}">{entry}</g>'
        marks.append(entry)
        if slot == cursor:
            marks.append(text_element(left, baseline, CURSOR_MARKER, "bright"))
    return marks


def format_cost(cost: float) -> str:
    return f"${cost:.4f}" if cost < CENT else f"${cost:.2f}"


def readout_marks(
    curve: EffortCurve, slot: int, row_count: int, width: float
) -> list[str]:
    if not curve.points:
        return []
    left = legend_left(width)
    header = legend_row_baseline(row_count) + READOUT_GAP
    marks = [
        f'<circle cx="{left + 6:.1f}" cy="{header - 5:.1f}" r="6" '
        f'fill="{SERIES_COLORS[slot]}"/>'
        + text_element(left + 20, header, curve.model, "bright")
    ]
    cheapest_first = sorted(curve.points, key=lambda point: point.cost_per_task)
    for row, point in enumerate(cheapest_first, start=1):
        baseline = header + row * LEGEND_ROW_HEIGHT
        marks.append(
            text_element(left, baseline, point.effort)
            + text_element(
                left + READOUT_COST_COLUMN,
                baseline,
                format_cost(point.cost_per_task),
                anchor="end",
            )
            + text_element(
                left + READOUT_SCORE_COLUMN,
                baseline,
                f"{point.score:.1f}",
                anchor="end",
            )
        )
    return marks


def tab_marks(layer_names: Sequence[str], active_layer: int) -> list[str]:
    marks = []
    x = float(LEFT_MARGIN)
    baseline = TOP_MARGIN - TAB_BASELINE_OFFSET
    for index, name in enumerate(layer_names):
        is_active = index == active_layer
        marks.append(text_element(x, baseline, name, "bright" if is_active else ""))
        if is_active:
            underline_end = x + len(name) * TAB_UNDERLINE_CHARACTER_WIDTH
            marks.append(
                f'<line stroke="{BRIGHT_COLOR}" stroke-width="2" x1="{x:.1f}" '
                f'x2="{underline_end:.1f}" y1="{baseline + TAB_UNDERLINE_OFFSET:.1f}" '
                f'y2="{baseline + TAB_UNDERLINE_OFFSET:.1f}"/>'
            )
        x += len(name) * CHARACTER_WIDTH + TAB_GAP
    return marks

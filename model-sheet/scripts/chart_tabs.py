from collections.abc import Sequence

from chart_scale import LEFT_MARGIN, TOP_MARGIN
from chart_series import BRIGHT_COLOR
from chart_text import CHARACTER_WIDTH, text_element

TAB_GAP = 32
TAB_BASELINE_OFFSET = 38
TAB_UNDERLINE_OFFSET = 6
TAB_UNDERLINE_CHARACTER_WIDTH = 7.4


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

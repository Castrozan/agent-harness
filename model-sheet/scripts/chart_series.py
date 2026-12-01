from dataclasses import dataclass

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
SURFACE_COLOR = "#191919"
DASH_PATTERN = "7 5"
MARKER_RADIUS = 6


@dataclass(frozen=True)
class SeriesStyle:
    color: str
    is_dashed: bool


def series_style(slot: int) -> SeriesStyle:
    return SeriesStyle(
        SERIES_COLORS[slot % len(SERIES_COLORS)], slot >= len(SERIES_COLORS)
    )


def marker_mark(x: float, y: float, style: SeriesStyle, css_class: str = "") -> str:
    class_attribute = f' class="{css_class}"' if css_class else ""
    fill = SURFACE_COLOR if style.is_dashed else style.color
    stroke = style.color if style.is_dashed else SURFACE_COLOR
    return (
        f'<circle{class_attribute} cx="{x:.1f}" cy="{y:.1f}" r="{MARKER_RADIUS}" '
        f'fill="{fill}" style="stroke:{stroke};stroke-width:2"/>'
    )

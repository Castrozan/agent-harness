from chart_scale import LEFT_MARGIN
from chart_text import CHARACTER_WIDTH, text_element

KEY_HINTS = (
    (("j", "k"), "model"),
    (("space",), "pin to compare"),
    (("h", "l"), "benchmark"),
    (("esc",), "back"),
    (("q",), "close"),
)
KEYCAP_HEIGHT = 22
KEYCAP_PADDING = 16
KEYCAP_GAP = 6
LABEL_GAP = 8
HINT_GAP = 28
BASELINE_OFFSET = 22
KEYCAP_ASCENT = 16


def keycap_mark(x: float, baseline: float, key: str) -> tuple[str, float]:
    width = len(key) * CHARACTER_WIDTH + KEYCAP_PADDING
    mark = (
        f'<rect x="{x:.1f}" y="{baseline - KEYCAP_ASCENT:.1f}" width="{width:.1f}" '
        f'height="{KEYCAP_HEIGHT}" rx="4" fill="#2a2a2a" stroke="#5a5a5a"/>'
        + text_element(x + width / 2, baseline, key, "keycap", "middle")
    )
    return mark, width


def key_hint_marks(height: float) -> list[str]:
    baseline = height - BASELINE_OFFSET
    marks = []
    x = float(LEFT_MARGIN)
    for keys, label in KEY_HINTS:
        for key in keys:
            keycap, width = keycap_mark(x, baseline, key)
            marks.append(keycap)
            x += width + KEYCAP_GAP
        x += LABEL_GAP - KEYCAP_GAP
        marks.append(text_element(x, baseline, label, "hint"))
        x += len(label) * CHARACTER_WIDTH + HINT_GAP
    return marks

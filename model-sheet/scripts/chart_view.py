from dataclasses import dataclass, replace

DOWN_KEYS = (b"j", b"\x1b[B")
UP_KEYS = (b"k", b"\x1b[A")
NEXT_LAYER_KEYS = (b"l", b"\x1b[C")
PREVIOUS_LAYER_KEYS = (b"h", b"\x1b[D")
PIN_KEY = b" "
ESCAPE_KEY = b"\x1b"
CLOSING_KEYS = (b"q", b"Q")


@dataclass(frozen=True)
class ChartView:
    active_layer: int = 0
    cursor: int | None = None
    pinned_slots: frozenset[int] = frozenset()

    @property
    def highlighted_slots(self) -> frozenset[int]:
        if self.cursor is None:
            return self.pinned_slots
        return self.pinned_slots | {self.cursor}


def view_after_key(
    view: ChartView, key: bytes, layer_count: int, curve_count: int
) -> ChartView:
    if key in DOWN_KEYS and curve_count:
        cursor = 0 if view.cursor is None else min(view.cursor + 1, curve_count - 1)
        return replace(view, cursor=cursor)
    if key in UP_KEYS and view.cursor is not None:
        return replace(view, cursor=view.cursor - 1 if view.cursor else None)
    if key in NEXT_LAYER_KEYS and layer_count:
        return replace(view, active_layer=min(view.active_layer + 1, layer_count - 1))
    if key in PREVIOUS_LAYER_KEYS:
        return replace(view, active_layer=max(view.active_layer - 1, 0))
    if key == PIN_KEY and view.cursor is not None:
        return replace(view, pinned_slots=view.pinned_slots ^ {view.cursor})
    if key == ESCAPE_KEY and view.highlighted_slots:
        return ChartView(active_layer=view.active_layer)
    return view


def closes_window(view: ChartView, key: bytes) -> bool:
    if key in CLOSING_KEYS:
        return True
    return key == ESCAPE_KEY and not view.highlighted_slots

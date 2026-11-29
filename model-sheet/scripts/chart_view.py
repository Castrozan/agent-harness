from collections.abc import Callable
from dataclasses import dataclass, replace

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

    def within(self, curve_count: int) -> "ChartView":
        slots = frozenset(range(curve_count))
        return replace(
            self,
            cursor=self.cursor if self.cursor in slots else None,
            pinned_slots=self.pinned_slots & slots,
        )


@dataclass(frozen=True)
class ChartExtent:
    layer_count: int
    curve_count: int


def cursor_moved_down(view: ChartView, extent: ChartExtent) -> ChartView:
    if not extent.curve_count:
        return view
    last_slot = extent.curve_count - 1
    cursor = 0 if view.cursor is None else min(view.cursor + 1, last_slot)
    return replace(view, cursor=cursor)


def cursor_moved_up(view: ChartView, extent: ChartExtent) -> ChartView:
    if view.cursor is None:
        return view
    return replace(view, cursor=view.cursor - 1 if view.cursor else None)


def next_layer_shown(view: ChartView, extent: ChartExtent) -> ChartView:
    last_layer = max(extent.layer_count - 1, 0)
    return replace(view, active_layer=min(view.active_layer + 1, last_layer))


def previous_layer_shown(view: ChartView, extent: ChartExtent) -> ChartView:
    return replace(view, active_layer=max(view.active_layer - 1, 0))


def cursor_pin_toggled(view: ChartView, extent: ChartExtent) -> ChartView:
    if view.cursor is None:
        return view
    return replace(view, pinned_slots=view.pinned_slots ^ {view.cursor})


def overview_restored(view: ChartView, extent: ChartExtent) -> ChartView:
    return ChartView(active_layer=view.active_layer)


ViewTransition = Callable[[ChartView, ChartExtent], ChartView]
TRANSITION_BY_KEY: dict[bytes, ViewTransition] = {
    b"j": cursor_moved_down,
    b"\x1b[B": cursor_moved_down,
    b"k": cursor_moved_up,
    b"\x1b[A": cursor_moved_up,
    b"l": next_layer_shown,
    b"\x1b[C": next_layer_shown,
    b"h": previous_layer_shown,
    b"\x1b[D": previous_layer_shown,
    b" ": cursor_pin_toggled,
    ESCAPE_KEY: overview_restored,
}


def view_after_key(view: ChartView, key: bytes, extent: ChartExtent) -> ChartView:
    transition = TRANSITION_BY_KEY.get(key)
    if transition is None:
        return view
    return transition(view, extent)


def closes_window(view: ChartView, key: bytes) -> bool:
    if key in CLOSING_KEYS:
        return True
    return key == ESCAPE_KEY and not view.highlighted_slots

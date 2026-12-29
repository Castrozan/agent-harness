import base64
import fcntl
import os
import select
import signal
import struct
import sys
import termios
import tty
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from functools import partial
from types import FrameType

from chart_data import ChartLayer
from chart_raster import TerminalSize, rasterize_chart
from chart_view import ChartExtent, ChartView, closes_window, view_after_key

CLEAR_SCREEN = "\x1b[2J\x1b[H"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLOSE_HINT = "q or esc: close"
KEY_READ_BYTES = 16
INLINE_IMAGE_TERMINALS = ("WezTerm", "iTerm.app")
KITTY_CHUNK_BYTES = 4096
KITTY_DELETE_IMAGES = "\x1b_Ga=d,d=A,q=2\x1b\\"
NO_MATCH_NOTICE = "no declared model matched the benchmark data"
CHART_UNAVAILABLE_NOTICE = (
    "Chart unavailable: the terminal reports no pixel size or rsvg-convert failed."
)


def ignore_signal(signal_number: int, frame: FrameType | None) -> None:
    return


def terminal_size() -> TerminalSize:
    try:
        packed = fcntl.ioctl(sys.stdout.fileno(), termios.TIOCGWINSZ, bytes(8))
    except OSError:
        return TerminalSize(0, 0, 0, 0)
    return TerminalSize(*struct.unpack("HHHH", packed))


def paint_chart_page(layers: tuple[ChartLayer, ...], view: ChartView) -> bool:
    size = terminal_size()
    png = rasterize_chart(layers, view, size)
    if png is None:
        return False
    payload = base64.b64encode(png).decode("ascii")
    sys.stdout.write(f"{CLEAR_SCREEN}{image_escape(png, payload)}")
    sys.stdout.flush()
    return True


def image_escape(png: bytes, payload: str) -> str:
    if os.environ.get("TERM_PROGRAM") in INLINE_IMAGE_TERMINALS:
        return (
            f"\x1b]1337;File=inline=1;size={len(png)};doNotMoveCursor=1:{payload}\x07"
        )
    return kitty_image_escape(payload)


def kitty_image_escape(payload: str) -> str:
    chunks = [
        payload[start : start + KITTY_CHUNK_BYTES]
        for start in range(0, len(payload), KITTY_CHUNK_BYTES)
    ]
    first, *rest = chunks
    keys = ["a=T,f=100,C=1,q=2"] + [""] * len(rest)
    return KITTY_DELETE_IMAGES + "".join(
        f"\x1b_G{key}{',' if key else ''}m={int(index < len(chunks) - 1)};{chunk}\x1b\\"
        for index, (key, chunk) in enumerate(zip(keys, [first, *rest]))
    )


def paint_notice_page(notice_line: str) -> bool:
    sys.stdout.write(f"{CLEAR_SCREEN}{notice_line}\n{CLOSE_HINT}")
    sys.stdout.flush()
    return True


def read_key(resize_descriptor: int) -> bytes | None:
    readable, _, _ = select.select([sys.stdin.fileno(), resize_descriptor], [], [])
    if resize_descriptor in readable:
        os.read(resize_descriptor, 4096)
        return None
    return os.read(sys.stdin.fileno(), KEY_READ_BYTES)


def ends_session(view: ChartView, key: bytes) -> bool:
    return not key or closes_window(view, key)


def closed_before_resize(resize_descriptor: int) -> bool:
    while True:
        key = read_key(resize_descriptor)
        if key is None:
            return False
        if ends_session(ChartView(), key):
            return True


def show_page(paint: Callable[[], bool], resize_descriptor: int) -> bool:
    while paint():
        if closed_before_resize(resize_descriptor):
            return True
    return False


def next_view(
    layers: tuple[ChartLayer, ...],
    view: ChartView,
    resize_descriptor: int,
) -> ChartView | None:
    extent = ChartExtent(len(layers), len(layers[0].curves))
    while True:
        key = read_key(resize_descriptor)
        if key is None:
            return view
        if ends_session(view, key):
            return None
        changed_view = view_after_key(view, key, extent)
        if changed_view != view:
            return changed_view


def show_chart_view(layers: tuple[ChartLayer, ...], resize_descriptor: int) -> bool:
    view: ChartView | None = ChartView()
    while view is not None:
        if not paint_chart_page(layers, view):
            return False
        view = next_view(layers, view, resize_descriptor)
    return True


@contextmanager
def keypress_session() -> Iterator[int]:
    descriptor = sys.stdin.fileno()
    saved_attributes = termios.tcgetattr(descriptor)
    resize_read_end, resize_write_end = os.pipe()
    os.set_blocking(resize_write_end, False)
    previous_wakeup_descriptor = signal.set_wakeup_fd(resize_write_end)
    previous_handler = signal.signal(signal.SIGWINCH, ignore_signal)
    try:
        tty.setcbreak(descriptor)
        sys.stdout.write(HIDE_CURSOR)
        yield resize_read_end
    finally:
        sys.stdout.write(SHOW_CURSOR)
        sys.stdout.flush()
        termios.tcsetattr(descriptor, termios.TCSADRAIN, saved_attributes)
        signal.signal(signal.SIGWINCH, previous_handler)
        signal.set_wakeup_fd(previous_wakeup_descriptor)
        os.close(resize_read_end)
        os.close(resize_write_end)


def unavailable_notice(layers: Sequence[ChartLayer], notice: str) -> str:
    if layers:
        return CHART_UNAVAILABLE_NOTICE
    return f"No effort curves: {notice or NO_MATCH_NOTICE}."


def show_chart_window(layers: tuple[ChartLayer, ...], notice: str) -> None:
    with keypress_session() as resize_descriptor:
        if layers and show_chart_view(layers, resize_descriptor):
            return
        show_page(
            partial(paint_notice_page, unavailable_notice(layers, notice)),
            resize_descriptor,
        )

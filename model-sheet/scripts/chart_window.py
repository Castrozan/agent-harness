import base64
import fcntl
import os
import select
import signal
import struct
import subprocess
import sys
import termios
import tty
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from functools import lru_cache, partial
from types import FrameType

from chart_data import ChartLayer
from chart_image import chart_svg
from chart_view import ChartView, closes_window, view_after_key

CLEAR_SCREEN = "\x1b[2J\x1b[H"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
LOGICAL_CELL_HEIGHT = 27
CLOSE_HINT = "q or esc: close"
KEY_READ_BYTES = 16
RASTER_CACHE_SIZE = 64
NO_MATCH_NOTICE = "no declared model matched the benchmark data"
CHART_UNAVAILABLE_NOTICE = (
    "Chart unavailable: the terminal reports no pixel size or rsvg-convert failed."
)


@dataclass(frozen=True)
class TerminalSize:
    rows: int
    columns: int
    pixel_width: int
    pixel_height: int


def ignore_signal(signal_number: int, frame: FrameType | None) -> None:
    return


def terminal_size() -> TerminalSize:
    try:
        packed = fcntl.ioctl(sys.stdout.fileno(), termios.TIOCGWINSZ, bytes(8))
    except OSError:
        return TerminalSize(0, 0, 0, 0)
    return TerminalSize(*struct.unpack("HHHH", packed))


@lru_cache(maxsize=RASTER_CACHE_SIZE)
def rasterize_chart(
    layers: tuple[ChartLayer, ...], view: ChartView, size: TerminalSize
) -> bytes | None:
    if not layers or not (size.rows and size.pixel_width and size.pixel_height):
        return None
    cell_height = size.pixel_height // size.rows
    image_width = size.pixel_width
    image_height = size.pixel_height - cell_height
    if image_height <= 0:
        return None
    scale = cell_height / LOGICAL_CELL_HEIGHT
    svg = chart_svg(
        layers,
        view.active_layer,
        view.cursor,
        view.pinned_slots,
        image_width / scale,
        image_height / scale,
    )
    try:
        completed = subprocess.run(
            ["rsvg-convert", "-w", str(image_width), "-h", str(image_height)],
            input=svg.encode(),
            capture_output=True,
        )
    except FileNotFoundError:
        return None
    return completed.stdout if completed.returncode == 0 else None


def paint_chart_page(layers: tuple[ChartLayer, ...], view: ChartView) -> bool:
    size = terminal_size()
    png = rasterize_chart(layers, view, size)
    if png is None:
        return False
    payload = base64.b64encode(png).decode("ascii")
    sys.stdout.write(
        f"{CLEAR_SCREEN}\x1b]1337;File=inline=1;size={len(png)}:{payload}\x07"
    )
    sys.stdout.flush()
    return True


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


def show_page(paint: Callable[[], bool], resize_descriptor: int) -> bool:
    while True:
        if not paint():
            return False
        while True:
            key = read_key(resize_descriptor)
            if key is None:
                break
            if not key or closes_window(ChartView(), key):
                return True


def next_view(
    layers: tuple[ChartLayer, ...],
    view: ChartView,
    resize_descriptor: int,
) -> ChartView | None:
    while True:
        key = read_key(resize_descriptor)
        if key is None:
            return view
        if not key or closes_window(view, key):
            return None
        changed_view = view_after_key(view, key, len(layers), len(layers[0].curves))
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

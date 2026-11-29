import base64
import fcntl
import os
import signal
import struct
import subprocess
import sys
import termios
import tty
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from functools import partial
from types import FrameType

from chart_image import chart_svg
from effort_curves import EffortCurve

CLEAR_SCREEN = "\x1b[2J\x1b[H"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
DIM = "\x1b[2m"
RESET = "\x1b[0m"
LOGICAL_CELL_HEIGHT = 27
CHART_HINT = "any key: model lineup"
SHEET_HINT = "any key: close"
NO_MATCH_NOTICE = "no declared model matched the benchmark data"
CHART_UNAVAILABLE_NOTICE = (
    "Chart unavailable: the terminal reports no pixel size or rsvg-convert failed."
)


class TerminalResized(Exception):
    pass


@dataclass(frozen=True)
class TerminalSize:
    rows: int
    columns: int
    pixel_width: int
    pixel_height: int


def raise_terminal_resized(signal_number: int, frame: FrameType | None) -> None:
    raise TerminalResized


def terminal_size() -> TerminalSize:
    try:
        packed = fcntl.ioctl(sys.stdout.fileno(), termios.TIOCGWINSZ, bytes(8))
    except OSError:
        return TerminalSize(0, 0, 0, 0)
    return TerminalSize(*struct.unpack("HHHH", packed))


def rasterize_chart(curves: Sequence[EffortCurve], size: TerminalSize) -> bytes | None:
    if not curves or not (size.rows and size.pixel_width and size.pixel_height):
        return None
    cell_height = size.pixel_height // size.rows
    image_width = size.pixel_width
    image_height = size.pixel_height - cell_height
    if image_height <= 0:
        return None
    scale = cell_height / LOGICAL_CELL_HEIGHT
    svg = chart_svg(curves, image_width / scale, image_height / scale)
    try:
        completed = subprocess.run(
            ["rsvg-convert", "-w", str(image_width), "-h", str(image_height)],
            input=svg.encode(),
            capture_output=True,
        )
    except FileNotFoundError:
        return None
    return completed.stdout if completed.returncode == 0 else None


def paint_chart_page(curves: Sequence[EffortCurve]) -> bool:
    size = terminal_size()
    png = rasterize_chart(curves, size)
    if png is None:
        return False
    payload = base64.b64encode(png).decode("ascii")
    sys.stdout.write(
        f"{CLEAR_SCREEN}\x1b]1337;File=inline=1;size={len(png)}:{payload}\x07"
        f"\x1b[{size.rows};1H{DIM}{CHART_HINT}{RESET}"
    )
    sys.stdout.flush()
    return True


def paint_sheet_page(notice_line: str, sheet: str) -> bool:
    lines = [notice_line] if notice_line else []
    sys.stdout.write(
        CLEAR_SCREEN + "\n".join([*lines, sheet]) + f"\n{DIM}{SHEET_HINT}{RESET}"
    )
    sys.stdout.flush()
    return True


def wait_for_key() -> None:
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGWINCH})
    os.read(sys.stdin.fileno(), 1)


def show_page(paint: Callable[[], bool]) -> bool:
    while True:
        signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGWINCH})
        if not paint():
            return False
        try:
            wait_for_key()
        except TerminalResized:
            continue
        return True


@contextmanager
def keypress_session() -> Iterator[None]:
    descriptor = sys.stdin.fileno()
    saved_attributes = termios.tcgetattr(descriptor)
    previous_handler = signal.signal(signal.SIGWINCH, raise_terminal_resized)
    try:
        tty.setcbreak(descriptor)
        sys.stdout.write(HIDE_CURSOR)
        yield
    finally:
        sys.stdout.write(SHOW_CURSOR)
        sys.stdout.flush()
        termios.tcsetattr(descriptor, termios.TCSADRAIN, saved_attributes)
        signal.signal(signal.SIGWINCH, previous_handler)
        signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGWINCH})


def unavailable_notice(curves: Sequence[EffortCurve], notice: str) -> str:
    if curves:
        return CHART_UNAVAILABLE_NOTICE
    return f"No effort curves: {notice or NO_MATCH_NOTICE}."


def show_chart_window(curves: Sequence[EffortCurve], notice: str, sheet: str) -> None:
    with keypress_session():
        chart_shown = show_page(partial(paint_chart_page, curves))
        notice_line = "" if chart_shown else unavailable_notice(curves, notice)
        show_page(partial(paint_sheet_page, notice_line, sheet))

import subprocess
from dataclasses import dataclass
from functools import lru_cache

from chart_data import ChartLayer
from chart_image import chart_svg
from chart_view import ChartView

LOGICAL_CELL_HEIGHT = 27
RASTER_CACHE_SIZE = 64
RASTERIZE_TIMEOUT_SECONDS = 10


@dataclass(frozen=True)
class TerminalSize:
    rows: int
    columns: int
    pixel_width: int
    pixel_height: int


@dataclass(frozen=True)
class ImageGeometry:
    width: int
    height: int
    scale: float


def image_geometry(size: TerminalSize) -> ImageGeometry | None:
    if not (size.rows and size.pixel_width and size.pixel_height):
        return None
    cell_height = size.pixel_height // size.rows
    image_height = size.pixel_height - cell_height
    if min(cell_height, image_height) <= 0:
        return None
    return ImageGeometry(
        size.pixel_width, image_height, cell_height / LOGICAL_CELL_HEIGHT
    )


def png_from_svg(svg: str, geometry: ImageGeometry) -> bytes | None:
    try:
        completed = subprocess.run(
            ["rsvg-convert", "-w", str(geometry.width), "-h", str(geometry.height)],
            input=svg.encode(),
            capture_output=True,
            check=False,
            timeout=RASTERIZE_TIMEOUT_SECONDS,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    return completed.stdout if completed.returncode == 0 else None


@lru_cache(maxsize=RASTER_CACHE_SIZE)
def rasterize_chart(
    layers: tuple[ChartLayer, ...], view: ChartView, size: TerminalSize
) -> bytes | None:
    geometry = image_geometry(size)
    if not layers or geometry is None:
        return None
    svg = chart_svg(
        layers, view, geometry.width / geometry.scale, geometry.height / geometry.scale
    )
    return png_from_svg(svg, geometry)

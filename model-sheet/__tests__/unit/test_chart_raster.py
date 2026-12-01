from hypothesis import given
from hypothesis import strategies as st

from chart_raster import TerminalSize, image_geometry


@given(
    st.integers(1, 400),
    st.integers(1, 1000),
    st.integers(1, 8000),
    st.integers(0, 8000),
)
def test_the_image_fills_every_pixel_row_the_terminal_reports(
    rows, columns, pixel_width, pixel_height
):
    geometry = image_geometry(TerminalSize(rows, columns, pixel_width, pixel_height))

    if pixel_height < rows:
        assert geometry is None
    else:
        assert (geometry.width, geometry.height) == (pixel_width, pixel_height)

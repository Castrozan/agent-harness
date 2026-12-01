import html

CHARACTER_WIDTH = 8
EDGE_PADDING = 24
NO_DATA_NOTICE = "No data for this benchmark"


def escaped(text: str) -> str:
    return html.escape(
        "".join(character if character.isprintable() else " " for character in text)
    )


def text_element(
    x: float,
    y: float,
    content: str,
    css_class: str = "",
    anchor: str = "start",
    fill: str = "",
) -> str:
    class_attribute = f' class="{css_class}"' if css_class else ""
    fill_attribute = f' style="fill:{fill}"' if fill else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}"'
        f"{class_attribute}{fill_attribute}>{escaped(content)}</text>"
    )

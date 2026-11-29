import html

CHARACTER_WIDTH = 8
EDGE_PADDING = 24


def escaped(text: str) -> str:
    return html.escape(
        "".join(character if character.isprintable() else " " for character in text)
    )


def text_element(
    x: float, y: float, content: str, css_class: str = "", anchor: str = "start"
) -> str:
    class_attribute = f' class="{css_class}"' if css_class else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}"{class_attribute}>'
        f"{escaped(content)}</text>"
    )

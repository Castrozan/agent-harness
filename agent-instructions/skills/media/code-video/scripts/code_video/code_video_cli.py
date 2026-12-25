import argparse
import sys
from pathlib import Path

from film_actions import (
    check_film,
    create_project,
    draw_sheet,
    draw_stills,
    render_film,
    render_score,
    replace_score,
)
from stage_browser import StageError


def seconds_list(text):
    return [float(part) for part in text.split(",")]


def add_drawing_options(parser, scale, samples):
    parser.add_argument("project", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scale", type=float, default=scale)
    parser.add_argument(
        "--samples", type=int, default=samples, help="sub-frames averaged per frame"
    )


def add_range_options(parser):
    parser.add_argument("--start", type=float, default=0, help="seconds")
    parser.add_argument("--end", type=float, help="seconds")


def parse_arguments():
    parser = argparse.ArgumentParser(
        prog="code-video",
        description="Render a film written as code, picture and sound, on the GPU.",
    )
    commands = parser.add_subparsers(required=True)

    new = commands.add_parser("new", help="copy the starter film into a new directory")
    new.add_argument("project", type=Path)
    new.set_defaults(action=create_project)

    still = commands.add_parser("still", help="draw full-quality frames as PNG")
    add_drawing_options(still, scale=1, samples=None)
    still.add_argument("--at", type=seconds_list, required=True, help="1.5,4,9.2")
    still.set_defaults(action=draw_stills)

    sheet = commands.add_parser("sheet", help="draw many frames into one image")
    add_drawing_options(sheet, scale=0.35, samples=4)
    add_range_options(sheet)
    sheet.add_argument("--count", type=int, default=24)
    sheet.add_argument("--columns", type=int, default=8)
    sheet.add_argument("--cell", type=int, default=230, help="pixels per frame")
    sheet.add_argument(
        "--cuts", action="store_true", help="one row of frames around each cut"
    )
    sheet.set_defaults(action=draw_sheet)

    score = commands.add_parser("score", help="render only the sound to WAV")
    score.add_argument("project", type=Path)
    score.add_argument("--out", type=Path, required=True)
    score.set_defaults(action=render_score)

    render = commands.add_parser("render", help="render the film with its sound")
    add_drawing_options(render, scale=1, samples=None)
    add_range_options(render)
    render.set_defaults(action=render_film)

    rescore = commands.add_parser(
        "rescore", help="replace a complete film's sound without drawing it again"
    )
    rescore.add_argument("project", type=Path)
    rescore.add_argument("--film", type=Path, required=True)
    rescore.set_defaults(action=replace_score)

    check = commands.add_parser("check", help="measure a complete rendered film")
    check.add_argument("film", type=Path)
    check.set_defaults(action=check_film)
    return parser.parse_args()


def main():
    options = parse_arguments()
    try:
        return options.action(options) or 0
    except (StageError, RuntimeError, OSError) as error:
        print(f"code-video: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

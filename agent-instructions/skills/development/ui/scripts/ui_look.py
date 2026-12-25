import argparse
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import Error, sync_playwright

MEASURE_LAYOUT = """
() => {
  const describe = (element) =>
    element.tagName.toLowerCase() +
    (element.id ? `#${element.id}` : "") +
    [...element.classList].map((name) => `.${name}`).join("");
  const width = document.documentElement.clientWidth;
  const pageWidth = document.documentElement.scrollWidth;
  const visible = [...document.querySelectorAll("body *")].filter((element) =>
    element.checkVisibility({ visibilityProperty: true, opacityProperty: true })
  );
  const unique = (elements) => [...new Set(elements.map(describe))].slice(0, 8);
  return {
    sideways_scroll_pixels: Math.max(0, pageWidth - width),
    past_the_right_edge:
      pageWidth > width
        ? unique(visible.filter((element) => element.getBoundingClientRect().right > width + 1))
        : [],
    cut_off_text: unique(
      visible.filter((element) => {
        const style = getComputedStyle(element);
        return (
          element.clientWidth > 1 &&
          element.scrollWidth > element.clientWidth + 1 &&
          ["hidden", "clip"].includes(style.overflowX) &&
          element.innerText?.trim()
        );
      })
    ),
  };
}
"""

RUN_ACCESSIBILITY_RULES = """
async () => {
  const result = await axe.run(document, {
    runOnly: ["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"],
    resultTypes: ["violations"],
  });
  return result.violations.map((violation) => ({
    rule: violation.id,
    help: violation.help,
    count: violation.nodes.length,
    examples: violation.nodes.slice(0, 3).map((node) => node.target.join(" ")),
  }));
}
"""


def named_state(text):
    name, separator, script = text.partition("=")
    if not separator or not name.isidentifier() or not script:
        raise argparse.ArgumentTypeError("write a state as NAME=JAVASCRIPT")
    return name, script


def parse_arguments(arguments):
    parser = argparse.ArgumentParser(
        prog="ui-look",
        description="Screenshot a web page at several widths in a private headless Chrome and measure "
        "sideways scroll, cut off text and WCAG A and AA violations.",
    )
    parser.add_argument("page", help="URL or path of an HTML file")
    parser.add_argument(
        "--output", required=True, type=Path, help="directory for the screenshots"
    )
    parser.add_argument("--widths", type=int, nargs="+", default=[1440, 768, 375])
    parser.add_argument(
        "--scheme", choices=["light", "dark"], nargs="+", default=["light", "dark"]
    )
    parser.add_argument(
        "--state",
        type=named_state,
        action="append",
        default=[],
        metavar="NAME=JAVASCRIPT",
        help="also capture the page after running this script, such as one that opens a dialog; repeatable",
    )
    parser.add_argument(
        "--full-page",
        action="store_true",
        help="capture the whole page, not the first screen",
    )
    return parser.parse_args(arguments)


def page_address(page):
    path = Path(page).expanduser()
    return path.resolve().as_uri() if path.is_file() else page


def look(browser, address, width, scheme, state, arguments, accessibility_rules):
    name, script = state
    height = 812 if width < 600 else 900
    context = browser.new_context(
        viewport={"width": width, "height": height},
        color_scheme=scheme,
        reduced_motion="reduce",
        has_touch=width < 600,
        bypass_csp=True,
    )
    try:
        page = context.new_page()
        console_errors = []
        page.on("pageerror", lambda error: console_errors.append(str(error)))
        page.goto(address, wait_until="load")
        page.wait_for_timeout(1000)
        if script:
            page.evaluate(f"async () => {{ {script} }}")
            page.wait_for_timeout(500)
        screenshot = arguments.output / f"{name}-{width}-{scheme}.png"
        page.screenshot(path=screenshot, full_page=arguments.full_page)
        layout = page.evaluate(MEASURE_LAYOUT)
        page.evaluate(accessibility_rules)
        return {
            "state": name,
            "width": width,
            "scheme": scheme,
            "screenshot": str(screenshot),
            **layout,
            "accessibility": page.evaluate(RUN_ACCESSIBILITY_RULES),
            "page_errors": console_errors,
        }
    finally:
        context.close()


def main(arguments):
    arguments = parse_arguments(arguments)
    arguments.output = arguments.output.expanduser().resolve()
    arguments.output.mkdir(parents=True, exist_ok=True)
    accessibility_rules = Path(os.environ["UI_LOOK_AXE_SCRIPT"]).read_text()
    address = page_address(arguments.page)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=os.environ["UI_LOOK_CHROME"]
        )
        try:
            for state in [("start", ""), *arguments.state]:
                for width in arguments.widths:
                    for scheme in arguments.scheme:
                        print(
                            json.dumps(
                                look(
                                    browser,
                                    address,
                                    width,
                                    scheme,
                                    state,
                                    arguments,
                                    accessibility_rules,
                                )
                            ),
                            flush=True,
                        )
        finally:
            browser.close()


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Error as error:
        sys.exit(f"ui-look: {error.message}")

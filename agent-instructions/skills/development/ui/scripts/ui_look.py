import argparse
import json
import os
import subprocess
import sys
from itertools import product
from pathlib import Path

from playwright.sync_api import Error, sync_playwright

MEASURE_LAYOUT = r"""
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
  const shown = { visibilityProperty: true, opacityProperty: true };
  const screenHeight = window.innerHeight;
  const clippedTo = (element, box) => {
    let { left, top, right, bottom } = box;
    for (let parent = element; parent !== document.body && parent; parent = parent.assignedSlot ?? parent.parentElement ?? parent.getRootNode().host) {
      if (getComputedStyle(parent).overflow === "visible") continue;
      const edge = parent.getBoundingClientRect();
      left = Math.max(left, edge.left);
      top = Math.max(top, edge.top);
      right = Math.min(right, edge.right);
      bottom = Math.min(bottom, edge.bottom);
    }
    return { left, top, right, bottom };
  };
  const textNodes = (root) => {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
    const found = [];
    while (walker.nextNode()) {
      const node = walker.currentNode;
      if (node.nodeType === Node.TEXT_NODE) found.push(node);
      else if (node.shadowRoot) found.push(...textNodes(node.shadowRoot));
    }
    return found;
  };
  const text = [];
  let lowestText = 0;
  for (const node of textNodes(document.body)) {
    const element = node.parentElement ?? node.getRootNode().host;
    const words = (node.data.match(/\S*[\p{L}\p{N}]\S*/gu) ?? []).length;
    if (!words || !element.checkVisibility(shown) || element.matches("details:not([open])")) continue;
    const range = document.createRange();
    range.selectNodeContents(node);
    const box = range.getBoundingClientRect();
    const edge = element.getBoundingClientRect();
    if (Math.min(box.width, box.height, edge.width, edge.height) < 2) continue;
    const matrix = element.getScreenCTM?.();
    const scale = matrix ? Math.hypot(matrix.c, matrix.d) : 1;
    const pixels = Math.round(parseFloat(getComputedStyle(element).fontSize) * scale * 10) / 10;
    const seen = clippedTo(element, box);
    const onFirstScreen =
      Math.min(seen.bottom, screenHeight) - Math.max(seen.top, 0) > 1 &&
      Math.min(seen.right, width) - Math.max(seen.left, 0) > 1;
    lowestText = Math.max(lowestText, box.bottom);
    text.push({ element, words, pixels, onFirstScreen });
  }
  const count = (items) => items.reduce((total, item) => total + item.words, 0);
  const small = text.filter((item) => item.pixels < 14).sort((a, b) => b.words - a.words);
  const tallest = Math.max(document.documentElement.scrollHeight, lowestText);
  return {
    words_on_first_screen: count(text.filter((item) => item.onFirstScreen)),
    words_on_page: count(text),
    words_under_14_pixels: count(small),
    small_words_in: unique(small.map((item) => item.element)),
    smallest_text_pixels: text.length ? Math.min(...text.map((item) => item.pixels)) : null,
    text_sizes: new Set(text.map((item) => item.pixels)).size,
    screens_tall: Math.round((tallest / screenHeight) * 10) / 10,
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
        description="Screenshot a web page at several widths in the shared hidden browser and measure "
        "sideways scroll, cut off text and WCAG A and AA violations.",
    )
    parser.add_argument("page", type=page_address, help="URL or path of an HTML file")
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
        help="also capture the page half a second after this script finishes, such as one that opens a dialog; "
        "await anything slower inside it, because a timer it leaves running is not waited for; repeatable",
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


def look(browser, view, arguments, accessibility_rules):
    (name, script), width, scheme = view
    height = 812 if width < 600 else 900
    context = browser.new_context(
        viewport={"width": width, "height": height},
        color_scheme=scheme,
        reduced_motion="reduce",
        has_touch=width < 600,
        bypass_csp=True,
        service_workers="block",
    )
    try:
        page = context.new_page()
        console_errors = []
        page.on("pageerror", lambda error: console_errors.append(str(error)))
        page.goto(arguments.page, wait_until="load")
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


def hidden_browser_address():
    lease = subprocess.run(
        ["hidden-browser", "lease", str(os.getpid())], capture_output=True, text=True
    )
    if lease.returncode:
        sys.exit(f"ui-look: {lease.stderr.strip()}")
    return lease.stdout.strip()


def main(arguments):
    arguments = parse_arguments(arguments)
    arguments.output = arguments.output.expanduser().resolve()
    arguments.output.mkdir(parents=True, exist_ok=True)
    accessibility_rules = Path(os.environ["UI_LOOK_AXE_SCRIPT"]).read_text()
    with sync_playwright() as playwright:
        browser = playwright.chromium.connect_over_cdp(hidden_browser_address())
        captures = product(
            [("start", ""), *arguments.state], arguments.widths, arguments.scheme
        )
        for view in captures:
            findings = look(browser, view, arguments, accessibility_rules)
            print(json.dumps(findings), flush=True)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Error as error:
        sys.exit(f"ui-look: {error.message}")

import json
import subprocess
import tempfile
from pathlib import Path

from grok_conversation import GrokSearchError

CONNECTION_EXIT_CODE = 2
REPORTED_ERROR_PREFIXES = ("Error:", '[{"type":"text","text":"Error:')


def reports_error(output):
    return any(
        line.lstrip().startswith(REPORTED_ERROR_PREFIXES)
        for line in output.splitlines()
    )


class ChromeDevtools:
    def __init__(self, command_timeout_seconds):
        self.command_timeout_seconds = command_timeout_seconds

    def run(self, *arguments):
        try:
            completed = subprocess.run(
                ["chrome-devtools", *arguments],
                capture_output=True,
                text=True,
                timeout=self.command_timeout_seconds,
            )
        except FileNotFoundError as error:
            raise GrokSearchError(
                "chrome-devtools is not installed", CONNECTION_EXIT_CODE
            ) from error
        except subprocess.TimeoutExpired as error:
            raise GrokSearchError(
                f"chrome-devtools {arguments[0]} timed out"
            ) from error
        if completed.returncode != 0 or reports_error(completed.stdout):
            output = (completed.stdout + completed.stderr).strip()
            raise GrokSearchError(
                f"chrome-devtools {arguments[0]} failed: {output[-500:]}"
            )
        return completed.stdout

    def connect(self):
        try:
            self.run("connect", "--timeout", "20")
            return
        except GrokSearchError:
            pass
        try:
            token = json.loads(self.run("connect", "--prepare"))["token"]
            self.run("connect", "--approve-once", token, "--timeout", "30")
        except (GrokSearchError, json.JSONDecodeError, KeyError) as error:
            raise GrokSearchError(
                f"Chrome DevTools could not attach to Chrome Global: {error}",
                CONNECTION_EXIT_CODE,
            ) from error

    def page_urls(self):
        pages = json.loads(self.run("list_pages", "--output-format", "json"))["pages"]
        return {page["id"]: page["url"] for page in pages}

    def open_background_page(self, url):
        existing_identifiers = set(self.page_urls())
        try:
            self.run("new_page", url, "--background", "--timeout", "30000")
        except GrokSearchError:
            pass
        opened = [
            identifier
            for identifier, page_url in self.page_urls().items()
            if identifier not in existing_identifiers and page_url.startswith(url)
        ]
        if not opened:
            raise GrokSearchError(f"could not open {url} in Chrome Global")
        return opened[0]

    def evaluate(self, page_identifier, function):
        with tempfile.TemporaryDirectory() as directory:
            output_path = Path(directory) / "result.json"
            self.run(
                "evaluate_script",
                function,
                "--pageId",
                str(page_identifier),
                "--waitForStableDom",
                "false",
                "--filePath",
                str(output_path),
            )
            return json.loads(output_path.read_text())

    def close_page(self, page_identifier):
        self.run("close_page", str(page_identifier))

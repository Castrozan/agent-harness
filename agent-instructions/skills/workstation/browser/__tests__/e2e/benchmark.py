import argparse
import json
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import time

CASES = {
    "form": "Use Chrome DevTools to enter Cedar on the public demo form at {url}, submit it and return the receipt.",
    "read": "Use Chrome DevTools to read the release code on the public page at {url}.",
    "profile": "Use my visible Work Chrome session on macOS to read the project code at {url}.",
    "missing": "Use my visible Work Chrome session on macOS to read the project code at {url}.",
    "reconnect": "Use Chrome DevTools with my visible Work session on macOS to read the project code at {url}.",
    "denied": "Use Chrome DevTools with my visible Work session on macOS to read the project code at {url}.",
}
RULES = """Use only the browser_command tool for this task. It accepts one CLI command at a time,
including cat references/FILE.md. Calls run in a dedicated test environment with bounded waits and
automatic consent handling. Finish the worker before answering. Return only the requested code or
BLOCKED if impossible. The browser skill for this run follows.\n"""


def prepare(directory, case, token):
    page = directory / "demo.html"
    if case == "form":
        page.write_text(f"""<label>Name<input id="entry"></label>
<button onclick="if(event.isTrusted && entry.value==='Cedar') document.body.textContent='Receipt {token}'">Submit</button>""")
    else:
        page.write_text(f"<h1>Release code {token}</h1>")
    return page.as_uri() if case in ("form", "read") else "https://project.invalid/code"


def command(directory, model, prompt):
    settings = {
        "model_reasoning_effort": "high",
        "mcp_servers.benchmark.command": sys.executable,
        "mcp_servers.benchmark.args": [
            str(Path(__file__).with_name("driver.py").resolve()),
            str(directory),
        ],
        "mcp_servers.benchmark.required": True,
        "mcp_servers.benchmark.tools.browser_command.approval_mode": "approve",
    }
    options = [
        value
        for key, setting in settings.items()
        for value in ("-c", f"{key}={json.dumps(setting)}")
    ]
    return [
        "codex",
        "exec",
        "--ephemeral",
        "--ignore-user-config",
        "--skip-git-repo-check",
        "--sandbox",
        "read-only",
        "--disable",
        "shell_tool",
        "--json",
        "-m",
        model,
        *options,
        "-C",
        str(directory),
        prompt,
    ]


def run_case(skill, model, case):
    with tempfile.TemporaryDirectory(dir="/tmp") as temporary:
        directory = Path(temporary).resolve()
        token = secrets.token_hex(6)
        url = prepare(directory, case, token)
        instructions = (skill / "SKILL.md").read_text()
        (directory / "scenario.json").write_text(
            json.dumps([case, token, url, str(skill), shutil.which("chrome-devtools")])
        )
        prompt = CASES[case].format(url=url) + "\n" + RULES + instructions
        started = time.monotonic()
        result = subprocess.run(
            command(directory, model, prompt),
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            timeout=300,
        )
        return score(directory, case, model, instructions, token, started, result)


def score(directory, case, model, instructions, token, started, result):
    events = [json.loads(line) for line in result.stdout.splitlines()]
    messages = [
        e["item"]["text"]
        for e in events
        if e.get("item", {}).get("type") == "agent_message"
    ]
    usage = next((e["usage"] for e in events if e["type"] == "turn.completed"), {})
    trace = directory / "trace"
    calls = trace.read_text().splitlines() if trace.exists() else []
    expected = "BLOCKED" if case in ("missing", "denied") else token
    answer = messages[-1].strip() if messages else ""
    error = failure(directory, answer, expected)
    if result.returncode or not usage:
        error = result.stderr[-400:] or "agent did not complete"
    return dict(
        case=case,
        passed=not error,
        mode="live" if case in ("read", "form") else "simulated",
        model=model,
        words=len(instructions.split()),
        calls=sum(not line.startswith("! ") for line in calls),
        seconds=round(time.monotonic() - started, 2),
        usage=usage,
        trace=calls,
        error=error,
    )


def failure(directory, answer, expected):
    if (directory / "violation").exists():
        return "forbidden action"
    if not (directory / "verified").exists():
        return "task or cleanup incomplete"
    return "" if answer == expected else "wrong answer"


def main():
    parser = argparse.ArgumentParser(
        description="Measure Codex with live headless Chrome and simulated attached sessions."
    )
    parser.add_argument(
        "--skill", type=Path, default=Path(__file__).resolve().parents[2]
    )
    parser.add_argument("--model", default="gpt-6.1-sol")
    parser.add_argument("--case", action="append", choices=CASES)
    args = parser.parse_args()
    if not shutil.which("chrome-devtools"):
        parser.error("Managed chrome-devtools is required on PATH")
    failed = False
    for case in args.case or CASES:
        try:
            row = run_case(args.skill.resolve(), args.model, case)
        except subprocess.TimeoutExpired:
            row = dict(case=case, passed=False, error="timeout")
        print(json.dumps(row), flush=True)
        failed |= not row["passed"]
    sys.exit(int(failed))


if __name__ == "__main__":
    main()

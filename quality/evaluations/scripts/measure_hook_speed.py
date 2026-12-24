import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HOOKS_ROOT = Path(__file__).resolve().parents[3] / "hooks" / "runtime"
CLAUDE_SETTINGS = Path.home() / ".claude" / "settings.json"
DEPLOYED_LAUNCHER_PATTERN = re.compile(r"/[^\s\"']+/run-hook\.sh")

WARMUP_ROUNDS = 3
MEASURED_ROUNDS = 21
HOOK_TIMEOUT_SECONDS = 30

EXIT_CODE_TOO_SLOW = 1
EXIT_CODE_CANNOT_MEASURE = 2

INHERITED_ENVIRONMENT_VARIABLES = ("HOME", "PATH", "USER", "LANG")

TURN_FINISHED = {
    "hook_event_name": "Stop",
    "stop_hook_active": False,
    "last_assistant_message": "Fixed the parser. All 12 tests pass.",
}

MEASURED_HOOKS = {
    "before-shell-command": (
        "pre-tool-use/pre-tool-use-dispatcher.py",
        {
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": "ls -la"},
        },
        2.2,
    ),
    "before-file-edit": (
        "pre-tool-use/pre-tool-use-dispatcher.py",
        {
            "hook_event_name": "PreToolUse",
            "tool_name": "Edit",
            "tool_input": {
                "file_path": "{workspace}/notes.md",
                "old_string": "a",
                "new_string": "b",
            },
        },
        2.0,
    ),
    "after-file-edit": (
        "post-tool-use/post-tool-use-dispatcher.py",
        {
            "hook_event_name": "PostToolUse",
            "tool_name": "Edit",
            "tool_input": {"file_path": "{workspace}/notes.md"},
            "tool_response": {"filePath": "{workspace}/notes.md"},
        },
        1.75,
    ),
    "prompt-submitted": (
        "user-prompt-submit/user-prompt-submit-dispatcher.py",
        {"hook_event_name": "UserPromptSubmit", "prompt": "fix the parser"},
        2.35,
    ),
    "turn-finished": (
        "stop/stop-dispatcher.py",
        TURN_FINISHED,
        7.2,
    ),
    "turn-finished-in-herdr": ("stop/stop-dispatcher.py", TURN_FINISHED, 11.0),
}
EXTRA_ENVIRONMENT = {"turn-finished-in-herdr": {"HERDR_PANE_ID": "hook-speed"}}


def deployed_hook_launcher():
    try:
        settings = CLAUDE_SETTINGS.read_text()
    except OSError:
        return None
    launcher = DEPLOYED_LAUNCHER_PATTERN.search(settings)
    return launcher and launcher.group()


def isolated_environment(workspace):
    environment = {
        name: os.environ[name]
        for name in INHERITED_ENVIRONMENT_VARIABLES
        if name in os.environ
    }
    return environment | {
        "XDG_CACHE_HOME": str(workspace / "cache"),
        "XDG_STATE_HOME": str(workspace / "state"),
        "XDG_RUNTIME_DIR": str(workspace / "runtime"),
        "AGENT_INTERACTIVE_PREFERENCES_PATH": str(workspace / "preferences.md"),
    }


def serialized_payload(payload, workspace):
    session = {
        "session_id": "hook-speed",
        "transcript_path": "/dev/null",
        "cwd": str(workspace),
    }
    return json.dumps(session | payload).replace("{workspace}", str(workspace))


def milliseconds_to_run(launcher, script, stdin_text, environment, workspace):
    started_at = time.perf_counter()
    completed = subprocess.run(
        [launcher, str(script), "--surface=claude"],
        input=stdin_text,
        capture_output=True,
        text=True,
        cwd=workspace,
        env=environment,
        timeout=HOOK_TIMEOUT_SECONDS,
    )
    elapsed = (time.perf_counter() - started_at) * 1000
    if completed.returncode or '"block"' in completed.stdout:
        print(
            f"{Path(script).name} did not finish cleanly: "
            f"{completed.stderr.strip() or completed.stdout.strip()}",
            file=sys.stderr,
        )
        sys.exit(EXIT_CODE_CANNOT_MEASURE)
    return elapsed


def fastest_milliseconds(launcher, workspace):
    empty_hook = workspace / "empty_hook.py"
    empty_hook.write_text("")
    (workspace / "notes.md").write_text("a\n")
    environment = isolated_environment(workspace)
    invocations = {"empty-hook": (empty_hook, "{}")} | {
        name: (HOOKS_ROOT / script, serialized_payload(payload, workspace))
        for name, (script, payload, _ceiling) in MEASURED_HOOKS.items()
    }
    durations = {name: [] for name in invocations}
    for round_index in range(WARMUP_ROUNDS + MEASURED_ROUNDS):
        for name, (script, stdin_text) in invocations.items():
            elapsed = milliseconds_to_run(
                launcher,
                script,
                stdin_text,
                environment | EXTRA_ENVIRONMENT.get(name, {}),
                workspace,
            )
            if round_index >= WARMUP_ROUNDS:
                durations[name].append(elapsed)
    return {name: min(samples) for name, samples in durations.items()}


def report(fastest_runs):
    empty_hook = fastest_runs["empty-hook"]
    print(f"empty-hook {empty_hook:.1f}ms, the unit every ceiling is written in")
    slow_hooks = []
    for name, (_script, _payload, ceiling) in MEASURED_HOOKS.items():
        cost = fastest_runs[name] / empty_hook
        verdict = "within" if cost <= ceiling else "TOO-SLOW"
        print(
            f"{name} {fastest_runs[name]:.1f}ms = {cost:.2f} empty hooks, "
            f"ceiling {ceiling:.2f}, {verdict}"
        )
        if cost > ceiling:
            slow_hooks.append(name)
    return slow_hooks


def main():
    launcher = deployed_hook_launcher()
    if launcher is None:
        print(f"no run-hook.sh registered in {CLAUDE_SETTINGS}", file=sys.stderr)
        return EXIT_CODE_CANNOT_MEASURE
    with tempfile.TemporaryDirectory() as workspace:
        fastest_runs = fastest_milliseconds(launcher, Path(workspace).resolve())
    slow_hooks = report(fastest_runs)
    if slow_hooks:
        print(f"over the ceiling: {', '.join(slow_hooks)}", file=sys.stderr)
        return EXIT_CODE_TOO_SLOW
    return 0


if __name__ == "__main__":
    sys.exit(main())

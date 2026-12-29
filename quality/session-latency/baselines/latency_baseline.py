import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import uuid
from collections.abc import Sequence
from pathlib import Path

BASELINES_DIRECTORY = Path(__file__).resolve().parent
HARNESSES = ("claude", "codex")
HARNESS_TIMEOUT_SECONDS = 3600
SETUP_AND_VERIFY_TIMEOUT_SECONDS = 600


def task_names() -> list[str]:
    return sorted(
        entry.name
        for entry in BASELINES_DIRECTORY.iterdir()
        if (entry / "instruction.txt").is_file()
    )


def default_runs_directory() -> Path:
    state_home = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local/state")
    return Path(state_home) / "dotfiles" / "latency-baseline"


def parse_arguments(argument_list: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run one replicable agent speed baseline and print its verdict."
    )
    parser.add_argument("task", choices=task_names())
    parser.add_argument("harness", choices=HARNESSES)
    parser.add_argument("label", help="names this run's directory")
    parser.add_argument("--model", required=True)
    parser.add_argument("--effort", required=True)
    parser.add_argument("--runs-directory", type=Path, default=default_runs_directory())
    return parser.parse_args(argument_list)


def harness_command(
    harness: str, model: str, effort: str, repository: Path, instruction: str
) -> list[str]:
    if harness == "claude":
        return [
            "claude",
            "-p",
            "--model",
            model,
            "--effort",
            effort,
            "--session-id",
            str(uuid.uuid4()),
            "--output-format",
            "json",
            instruction,
        ]
    return [
        "codex",
        "exec",
        "-m",
        model,
        "-c",
        f"model_reasoning_effort={effort}",
        "--cd",
        str(repository),
        "-s",
        "danger-full-access",
        "--json",
        instruction,
    ]


def run_harness(command: list[str], repository: Path, run_directory: Path) -> int:
    with (
        (run_directory / "agent.json").open("w") as agent_output,
        (run_directory / "agent.err").open("w") as agent_errors,
    ):
        return subprocess.run(
            command,
            cwd=repository,
            stdout=agent_output,
            stderr=agent_errors,
            timeout=HARNESS_TIMEOUT_SECONDS,
        ).returncode


def verify(task_directory: Path, repository: Path) -> dict:
    verdict = subprocess.run(
        [sys.executable, str(task_directory / "tests" / "verify.py"), str(repository)],
        capture_output=True,
        text=True,
        check=True,
        timeout=SETUP_AND_VERIFY_TIMEOUT_SECONDS,
    )
    return json.loads(verdict.stdout)


def main(argument_list: Sequence[str]) -> int:
    arguments = parse_arguments(argument_list)
    task_directory = BASELINES_DIRECTORY / arguments.task
    run_name = f"{arguments.task}-{arguments.harness}-{arguments.label}"
    run_directory = arguments.runs_directory / run_name
    shutil.rmtree(run_directory, ignore_errors=True)
    run_directory.mkdir(parents=True)
    repository = run_directory / "repo"
    subprocess.run(
        [
            sys.executable,
            str(task_directory / "environment" / "setup.py"),
            str(repository),
        ],
        check=True,
        capture_output=True,
        timeout=SETUP_AND_VERIFY_TIMEOUT_SECONDS,
    )
    instruction = (task_directory / "instruction.txt").read_text()
    started = time.monotonic()
    exit_status = run_harness(
        harness_command(
            arguments.harness,
            arguments.model,
            arguments.effort,
            repository,
            instruction,
        ),
        repository,
        run_directory,
    )
    wall_seconds = round(time.monotonic() - started, 1)
    verdict = verify(task_directory, repository)
    summary = {
        "run": run_name,
        "exit": exit_status,
        "wall_seconds": wall_seconds,
        "passed": verdict["passed"],
        "total": verdict["total"],
        "failed": [name for name, held in verdict["checks"].items() if not held],
    }
    (run_directory / "summary.json").write_text(json.dumps(summary) + "\n")
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

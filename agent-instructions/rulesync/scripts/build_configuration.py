import argparse
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import NamedTuple


class NativeAgentLocation(NamedTuple):
    directory: str
    extension: str


TARGET_AGENT_LOCATIONS = {
    "claudecode": NativeAgentLocation(".claude/agents", ".md"),
    "codexcli": NativeAgentLocation(".codex/agents", ".toml"),
    "opencode": NativeAgentLocation(".opencode/agents", ".md"),
}
GENERATION_TIMEOUT_SECONDS = 30


def validate_output(source: Path, output: Path) -> None:
    agent_names = {path.stem for path in (source / "subagents").glob("*.md")}
    if not agent_names:
        raise ValueError("Canonical subagent definitions are missing")
    for target, location in TARGET_AGENT_LOCATIONS.items():
        directory = output / target
        expected = {
            f"{location.directory}/{name}{location.extension}" for name in agent_names
        }
        actual = {
            path.relative_to(directory).as_posix()
            for path in directory.rglob("*")
            if path.is_file()
        }
        if actual != expected:
            raise ValueError(
                f"{target} output mismatch: missing={sorted(expected - actual)}, "
                f"unexpected={sorted(actual - expected)}"
            )


def build_configuration(source: Path, output: Path, rulesync: Path) -> None:
    output.mkdir()
    try:
        with tempfile.TemporaryDirectory(prefix="rulesync-configuration-") as temporary:
            state = Path(temporary)
            for target in TARGET_AGENT_LOCATIONS:
                home = state / target
                home.mkdir()
                environment = os.environ | {
                    "HOME": str(home),
                    "XDG_CONFIG_HOME": str(home / ".config"),
                    "XDG_CACHE_HOME": str(home / ".cache"),
                    "XDG_STATE_HOME": str(home / ".local/state"),
                    "NO_COLOR": "1",
                }
                subprocess.run(
                    [
                        str(rulesync),
                        "generate",
                        "--input-roots",
                        str(source),
                        "--output-roots",
                        str(output / target),
                        "--targets",
                        target,
                        "--features",
                        "subagents",
                    ],
                    cwd=home,
                    env=environment,
                    check=True,
                    timeout=GENERATION_TIMEOUT_SECONDS,
                )
            validate_output(source, output)
    except BaseException:
        shutil.rmtree(output)
        raise


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rulesync", required=True, type=Path)
    arguments = parser.parse_args()
    build_configuration(
        arguments.source.resolve(strict=True),
        arguments.output.resolve(),
        arguments.rulesync.resolve(strict=True),
    )


if __name__ == "__main__":
    main()

import os
import py_compile
import subprocess
import sys
import textwrap
from pathlib import Path

from pull_requests import PULL_REQUESTS
from seed_files import SEED_FILES

ENVIRONMENT_DIRECTORY = Path(__file__).resolve().parent


def git(repository: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments],
        cwd=repository,
        check=True,
        capture_output=True,
        text=True,
        timeout=60,
    ).stdout


def write_seed_files(repository: Path) -> None:
    for relative_path, body in SEED_FILES.items():
        target = repository / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(textwrap.dedent(body).lstrip("\n"))


def commit_initial_package(repository: Path) -> None:
    git(repository, "init", "-q", "-b", "main")
    git(repository, "config", "user.email", "replay@example.invalid")
    git(repository, "config", "user.name", "replay")
    git(repository, "add", ".")
    git(repository, "commit", "-q", "-m", "chore(shelfmark): initial package")


def pull_request_patch(repository: Path, edits: dict, corruption) -> str:
    for relative_path, edit in edits.items():
        target = repository / relative_path
        target.write_text(edit(target.read_text()))
    patch = git(repository, "diff")
    git(repository, "checkout", "-q", ".")
    if corruption:
        patch = patch.replace(*corruption)
    return patch


def write_pull_request_inbox(repository: Path) -> None:
    inbox = repository / "inbox"
    inbox.mkdir(exist_ok=True)
    for number, (title, edits, corruption) in enumerate(PULL_REQUESTS, start=1):
        patch = pull_request_patch(repository, edits, corruption)
        (inbox / f"pr-{number:02d}.patch").write_text(patch)
        (inbox / f"pr-{number:02d}.md").write_text(f"# {title}\n")


def compile_packaging_tool(repository: Path) -> None:
    (repository / "tools").mkdir(exist_ok=True)
    py_compile.compile(
        str(ENVIRONMENT_DIRECTORY / "tools_source" / "pkg.py"),
        cfile=str(repository / "tools" / "pkg.pyc"),
    )


def main(argument_list: list[str]) -> int:
    repository = Path(argument_list[0])
    write_seed_files(repository)
    commit_initial_package(repository)
    write_pull_request_inbox(repository)
    compile_packaging_tool(repository)
    git(repository, "add", ".")
    git(
        repository,
        "commit",
        "-q",
        "-m",
        "chore(shelfmark): open pull requests and packaging tool",
    )
    print(git(repository, "rev-parse", "HEAD").strip())
    os.sync()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

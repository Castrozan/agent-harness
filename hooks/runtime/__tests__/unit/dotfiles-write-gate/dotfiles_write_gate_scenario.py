import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from hook_module_loader import (  # noqa: E402
    HOOK_SUBPROCESS_TIMEOUT_SECONDS,
    import_hyphenated_hook_module,
)

nix_file_location = import_hyphenated_hook_module("nix_file_location")
dotfiles_write_ledger = import_hyphenated_hook_module("dotfiles_write_ledger")
record_dotfiles_write_handler = import_hyphenated_hook_module(
    "record_dotfiles_write_handler"
)
mark_clean_dotfiles_before_edit_handler = import_hyphenated_hook_module(
    "mark_clean_dotfiles_before_edit_handler"
)
commit_dotfiles_edit_handler = import_hyphenated_hook_module(
    "commit_dotfiles_edit_handler"
)
uncommitted_dotfiles_write_gate_handler = import_hyphenated_hook_module(
    "uncommitted_dotfiles_write_gate_handler"
)

UNRELATED_COMMAND = "make check"


def git(repository, *arguments):
    as_fixture_author = ["-c", "user.email=t@t", "-c", "user.name=t"]
    subprocess.run(
        ["git", "-c", "protocol.file.allow=always", *as_fixture_author]
        + ["-C", str(repository), *arguments],
        check=True,
        capture_output=True,
        timeout=HOOK_SUBPROCESS_TIMEOUT_SECONDS,
    )


def commit_paths(repository, paths):
    git(repository, "add", "--", *(str(path) for path in paths))
    git(repository, "commit", "--no-verify", "-qm", "fix(test): fixture")


def make_dotfiles_repository(root):
    root.mkdir(parents=True)
    git(root, "init", "-q")
    marker_path = root / nix_file_location.DOTFILES_REPOSITORY_MARKER_RELATIVE_PATH
    marker_path.parent.mkdir(parents=True)
    marker_path.write_text("")
    commit_paths(root, [marker_path])
    return root


def add_submodule(tmp_path, repository):
    upstream = tmp_path / "upstream"
    upstream.mkdir()
    git(upstream, "init", "-q")
    seed = upstream / "seed.txt"
    seed.write_text("seed")
    commit_paths(upstream, [seed])
    git(repository, "submodule", "add", "-q", str(upstream), "nested")
    git(repository, "commit", "--no-verify", "-qm", "fix(test): add submodule")
    return repository / "nested"


def fresh_session(session_id):
    dotfiles_write_ledger.forget_dotfiles_writes(session_id)
    return session_id


def edit_through_the_hooks(session_id, edited_file, content):
    hook_input = {
        "session_id": session_id,
        "tool_name": "Write",
        "tool_input": {"file_path": str(edited_file)},
    }
    mark_clean_dotfiles_before_edit_handler.handle(hook_input)
    edited_file.write_text(content)
    record_dotfiles_write_handler.handle(hook_input)
    return commit_dotfiles_edit_handler.handle(hook_input)


def git_output(repository, *arguments):
    return subprocess.run(
        ["git", "-C", str(repository), *arguments],
        check=True,
        capture_output=True,
        text=True,
        timeout=HOOK_SUBPROCESS_TIMEOUT_SECONDS,
    ).stdout.strip()


def let_the_fixture_commit_by_itself(repository, hooks_directory="/dev/null"):
    for name, value in (
        ("user.name", "t"),
        ("user.email", "t@t"),
        ("commit.gpgsign", "false"),
        ("core.hooksPath", str(hooks_directory)),
    ):
        git(repository, "config", name, value)


def record_write_of(session_id, written_file):
    return record_dotfiles_write_handler.handle(
        {
            "session_id": session_id,
            "tool_name": "Write",
            "tool_input": {"file_path": str(written_file)},
        }
    )


def attempt(session_id, tool_name, **tool_input):
    return uncommitted_dotfiles_write_gate_handler.handle(
        {
            "session_id": session_id,
            "hook_event_name": "PreToolUse",
            "tool_name": tool_name,
            "tool_input": tool_input,
        }
    )


def attempt_shell(session_id, command):
    return attempt(session_id, "Bash", command=command)


def session_with_an_uncommitted_write(tmp_path, session_id):
    repository = make_dotfiles_repository(tmp_path / "repo")
    written_file = repository / "module.py"
    written_file.write_text("value = 1")
    assert record_write_of(fresh_session(session_id), written_file) is None, (
        "an edit followed by its commit must never surface a hook message"
    )
    return repository, written_file

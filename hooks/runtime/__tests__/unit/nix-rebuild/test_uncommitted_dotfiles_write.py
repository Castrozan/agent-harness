import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from hook_module_loader import import_hyphenated_hook_module  # noqa: E402

nix_file_location = import_hyphenated_hook_module("nix_file_location")
session_scoped_path_ledger = import_hyphenated_hook_module("session_scoped_path_ledger")
record_dotfiles_write_handler = import_hyphenated_hook_module(
    "record_dotfiles_write_handler"
)
uncommitted_dotfiles_write_handler = import_hyphenated_hook_module(
    "uncommitted_dotfiles_write_handler"
)

LEDGER_NAME = record_dotfiles_write_handler.DOTFILES_WRITE_LEDGER_NAME


def git(repository, *arguments):
    subprocess.run(
        [
            "git",
            "-c",
            "protocol.file.allow=always",
            "-c",
            "user.email=t@t",
            "-c",
            "user.name=t",
            "-C",
            str(repository),
            *arguments,
        ],
        check=True,
        capture_output=True,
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
    session_scoped_path_ledger.read_and_clear_session_ledger(LEDGER_NAME, session_id)
    return session_id


def record_write_of(session_id, written_file):
    return record_dotfiles_write_handler.handle(
        {
            "session_id": session_id,
            "tool_name": "Write",
            "tool_input": {"file_path": str(written_file)},
        }
    )


def stop_the_turn(session_id, event_name="Stop", stop_hook_active=False):
    return uncommitted_dotfiles_write_handler.handle(
        {
            "session_id": session_id,
            "hook_event_name": event_name,
            "stop_hook_active": stop_hook_active,
        }
    )


def test_an_uncommitted_write_of_any_file_type_blocks_the_stop(tmp_path):
    session_id = fresh_session("pytest-dotfiles-write-untracked")
    repository = make_dotfiles_repository(tmp_path / "repo")
    written_file = repository / "notes" / "plan.md"
    written_file.parent.mkdir()
    written_file.write_text("draft")

    assert record_write_of(session_id, written_file) is None
    result = stop_the_turn(session_id)

    assert result.decision == "block"
    assert str(written_file) in result.reason


def test_the_block_holds_on_every_later_stop_until_the_write_is_committed(tmp_path):
    session_id = fresh_session("pytest-dotfiles-write-persistent")
    repository = make_dotfiles_repository(tmp_path / "repo")
    written_file = repository / "module.py"
    written_file.write_text("value = 1")
    record_write_of(session_id, written_file)

    assert stop_the_turn(session_id).decision == "block"
    assert stop_the_turn(session_id, stop_hook_active=True).decision == "block", (
        "a block that yields on the second stop is a reminder, not enforcement"
    )
    git(repository, "add", "--", str(written_file))
    assert stop_the_turn(session_id).decision == "block", "staged is still uncommitted"
    commit_paths(repository, [written_file])
    assert stop_the_turn(session_id) is None


def test_a_reverted_write_releases_the_stop(tmp_path):
    session_id = fresh_session("pytest-dotfiles-write-reverted")
    repository = make_dotfiles_repository(tmp_path / "repo")
    written_file = repository / "scratch.txt"
    written_file.write_text("x")
    record_write_of(session_id, written_file)
    os.remove(written_file)

    assert stop_the_turn(session_id) is None


def test_a_peer_leaving_the_checkout_dirty_never_blocks_this_session(tmp_path):
    session_id = fresh_session("pytest-dotfiles-write-peer")
    repository = make_dotfiles_repository(tmp_path / "repo")
    own_file = repository / "own.txt"
    own_file.write_text("mine")
    record_write_of(session_id, own_file)
    commit_paths(repository, [own_file])
    (repository / "peer.txt").write_text("someone else's work in progress")

    assert stop_the_turn(session_id) is None


def test_a_subagent_stop_is_never_held_for_its_parent_session(tmp_path):
    session_id = fresh_session("pytest-dotfiles-write-subagent")
    repository = make_dotfiles_repository(tmp_path / "repo")
    written_file = repository / "module.py"
    written_file.write_text("value = 1")
    record_write_of(session_id, written_file)

    assert stop_the_turn(session_id, event_name="SubagentStop") is None
    assert stop_the_turn(session_id).decision == "block", (
        "the subagent stop must leave the ledger for the session's own stop"
    )


def test_a_write_outside_the_dotfiles_repository_is_never_recorded(tmp_path):
    session_id = fresh_session("pytest-dotfiles-write-foreign")
    foreign_file = tmp_path / "someone-elses-project" / "main.py"
    foreign_file.parent.mkdir()
    foreign_file.write_text("x")
    git(foreign_file.parent, "init", "-q")
    record_write_of(session_id, foreign_file)

    assert stop_the_turn(session_id) is None


def test_a_submodule_write_blocks_until_the_superproject_records_its_commit(tmp_path):
    session_id = fresh_session("pytest-dotfiles-write-submodule")
    repository = make_dotfiles_repository(tmp_path / "repo")
    submodule = add_submodule(tmp_path, repository)
    written_file = submodule / "feature.txt"
    written_file.write_text("new")
    record_write_of(session_id, written_file)

    assert str(written_file) in stop_the_turn(session_id).reason

    commit_paths(submodule, [written_file])
    result = stop_the_turn(session_id)
    assert result.decision == "block"
    assert str(submodule) in result.reason, (
        "a submodule commit the superproject does not point at leaves it dirty"
    )

    (submodule / "peer.txt").write_text("a peer's uncommitted submodule work")
    commit_paths(repository, [submodule])
    assert stop_the_turn(session_id) is None

import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from hook_module_loader import import_hyphenated_hook_module  # noqa: E402

nix_file_location = import_hyphenated_hook_module("nix_file_location")
dotfiles_write_ledger = import_hyphenated_hook_module("dotfiles_write_ledger")
record_dotfiles_write_handler = import_hyphenated_hook_module(
    "record_dotfiles_write_handler"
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
    dotfiles_write_ledger.read_and_clear_dotfiles_writes(session_id)
    return session_id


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
    assert record_write_of(fresh_session(session_id), written_file) is None
    return repository, written_file


def test_a_session_that_wrote_nothing_is_never_gated():
    session_id = fresh_session("pytest-write-gate-quiet")

    assert attempt_shell(session_id, UNRELATED_COMMAND) is None


def test_an_uncommitted_write_denies_unrelated_work_and_names_the_file(tmp_path):
    session_id = "pytest-write-gate-denies"
    _, written_file = session_with_an_uncommitted_write(tmp_path, session_id)

    for denied in (
        attempt_shell(session_id, UNRELATED_COMMAND),
        attempt_shell(session_id, f"git status && {UNRELATED_COMMAND}"),
        attempt_shell(session_id, f"git status; $({UNRELATED_COMMAND})"),
        attempt_shell(session_id, "echo done"),
        attempt(session_id, "Agent", prompt="go"),
        attempt(session_id, "WebFetch", url="https://example.com"),
    ):
        assert denied.decision == "deny"
        assert str(written_file) in denied.reason


def test_further_edits_reads_and_git_commands_pass_while_the_write_is_pending(
    tmp_path,
):
    session_id = "pytest-write-gate-allows"
    repository, written_file = session_with_an_uncommitted_write(tmp_path, session_id)

    assert attempt(session_id, "Edit", file_path=str(repository / "b.py")) is None
    assert attempt(session_id, "Read", file_path=str(written_file)) is None
    assert attempt(session_id, "apply_patch", input="*** Begin Patch") is None
    assert attempt_shell(session_id, f"cd {repository} && git add -- module.py") is None
    assert (
        attempt_shell(session_id, 'GIT_EDITOR=true git commit -m "x y" | tail -1')
        is None
    )
    assert attempt_shell(session_id, f"rm {written_file}") is None


def test_the_gate_opens_once_the_write_is_committed_or_reverted(tmp_path):
    session_id = "pytest-write-gate-opens"
    repository, written_file = session_with_an_uncommitted_write(tmp_path, session_id)

    git(repository, "add", "--", str(written_file))
    assert attempt_shell(session_id, UNRELATED_COMMAND).decision == "deny", (
        "staged is still uncommitted"
    )
    commit_paths(repository, [written_file])
    assert attempt_shell(session_id, UNRELATED_COMMAND) is None

    reverted_file = repository / "scratch.txt"
    reverted_file.write_text("x")
    record_write_of(session_id, reverted_file)
    os.remove(reverted_file)
    assert attempt_shell(session_id, UNRELATED_COMMAND) is None


def test_a_peer_leaving_the_checkout_dirty_never_gates_this_session(tmp_path):
    session_id = "pytest-write-gate-peer"
    repository, written_file = session_with_an_uncommitted_write(tmp_path, session_id)
    commit_paths(repository, [written_file])
    (repository / "peer.txt").write_text("someone else's work in progress")

    assert attempt_shell(session_id, UNRELATED_COMMAND) is None


def test_a_write_outside_the_dotfiles_repository_is_never_recorded(tmp_path):
    session_id = fresh_session("pytest-write-gate-foreign")
    foreign_file = tmp_path / "someone-elses-project" / "main.py"
    foreign_file.parent.mkdir()
    foreign_file.write_text("x")
    git(foreign_file.parent, "init", "-q")
    record_write_of(session_id, foreign_file)

    assert attempt_shell(session_id, UNRELATED_COMMAND) is None


def test_a_submodule_write_gates_until_the_superproject_records_its_commit(tmp_path):
    session_id = fresh_session("pytest-write-gate-submodule")
    repository = make_dotfiles_repository(tmp_path / "repo")
    submodule = add_submodule(tmp_path, repository)
    written_file = submodule / "feature.txt"
    written_file.write_text("new")
    record_write_of(session_id, written_file)

    assert str(written_file) in attempt_shell(session_id, UNRELATED_COMMAND).reason

    commit_paths(submodule, [written_file])
    denied = attempt_shell(session_id, UNRELATED_COMMAND)
    assert denied.decision == "deny"
    assert str(submodule) in denied.reason, (
        "a submodule commit the superproject does not point at leaves it dirty"
    )

    (submodule / "peer.txt").write_text("a peer's uncommitted submodule work")
    commit_paths(repository, [submodule])
    assert attempt_shell(session_id, UNRELATED_COMMAND) is None

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from dotfiles_write_gate_scenario import (  # noqa: E402
    UNRELATED_COMMAND,
    add_submodule,
    attempt,
    attempt_shell,
    commit_paths,
    fresh_session,
    git,
    make_dotfiles_repository,
    record_write_of,
    session_with_an_uncommitted_write,
)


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


def test_the_next_edit_waits_for_the_commit_unless_it_repairs_the_staged_write(
    tmp_path,
):
    session_id = "pytest-write-gate-edits"
    repository, written_file = session_with_an_uncommitted_write(tmp_path, session_id)
    other_file = repository / "b.py"
    patch = f"*** Begin Patch\n*** Update File: {other_file}\n"

    for edited_file in (written_file, other_file):
        denied = attempt(session_id, "Edit", file_path=str(edited_file))
        assert denied.decision == "deny"
    assert attempt(session_id, "apply_patch", input=patch).decision == "deny"

    git(repository, "add", "--", str(written_file))
    assert attempt(session_id, "Edit", file_path=str(written_file)) is None
    assert attempt(session_id, "Edit", file_path=str(other_file)).decision == "deny"

    written_file.write_text("value = 2")
    assert attempt(session_id, "Edit", file_path=str(written_file)).decision == "deny"

    commit_paths(repository, [written_file])
    assert attempt(session_id, "Edit", file_path=str(other_file)) is None


def test_reads_and_git_commands_pass_while_the_write_is_pending(tmp_path):
    session_id = "pytest-write-gate-allows"
    repository, written_file = session_with_an_uncommitted_write(tmp_path, session_id)

    assert attempt(session_id, "Read", file_path=str(written_file)) is None
    assert attempt_shell(session_id, f"cd {repository} && git add -- module.py") is None
    assert (
        attempt_shell(session_id, 'GIT_EDITOR=true git commit -m "x y" | tail -1')
        is None
    )
    message_body = "EOF'\nfix(x): y\n\nmake check; (done)\nEOF\n"
    for heredoc_commit in (
        f'git commit -m "$(cat <<\'{message_body})"',
        f"git commit -F - <<'{message_body}",
    ):
        assert attempt_shell(session_id, heredoc_commit) is None
        smuggled = f"{heredoc_commit}\n{UNRELATED_COMMAND}"
        assert attempt_shell(session_id, smuggled).decision == "deny"
    assert attempt_shell(session_id, f"rm {written_file}") is None


def test_the_gate_holds_only_this_sessions_uncommitted_dotfiles_writes(tmp_path):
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
    (repository / "peer.txt").write_text("someone else's work in progress")
    assert attempt_shell(session_id, UNRELATED_COMMAND) is None

    foreign_file = tmp_path / "someone-elses-project" / "main.py"
    foreign_file.parent.mkdir()
    foreign_file.write_text("x")
    git(foreign_file.parent, "init", "-q")
    assert record_write_of(session_id, foreign_file) is None
    assert attempt_shell(session_id, UNRELATED_COMMAND) is None


def test_a_submodule_write_gates_only_until_the_submodule_commits_it(tmp_path):
    session_id = fresh_session("pytest-write-gate-submodule")
    repository = make_dotfiles_repository(tmp_path / "repo")
    submodule = add_submodule(tmp_path, repository)
    written_file = submodule / "feature.txt"
    written_file.write_text("new")
    record_write_of(session_id, written_file)

    assert str(written_file) in attempt_shell(session_id, UNRELATED_COMMAND).reason

    (submodule / "peer.txt").write_text("a peer's uncommitted submodule work")
    commit_paths(submodule, [written_file])
    assert attempt_shell(session_id, UNRELATED_COMMAND) is None, (
        "the superproject pointer is shared by every session committing in the "
        "submodule, so no single session is held for it"
    )

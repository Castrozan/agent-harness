import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from dotfiles_write_gate_scenario import (  # noqa: E402
    UNRELATED_COMMAND,
    add_submodule,
    attempt_shell,
    edit_through_the_hooks,
    fresh_session,
    git,
    git_output,
    let_the_fixture_commit_by_itself,
    make_dotfiles_repository,
    session_with_an_uncommitted_write,
)


@pytest.fixture
def repository(tmp_path):
    root = make_dotfiles_repository(tmp_path / "repo")
    let_the_fixture_commit_by_itself(root)
    return root


def committed_files(repository):
    return git_output(
        repository, "show", "--format=", "--name-only", "HEAD"
    ).splitlines()


def test_each_edit_silently_becomes_its_own_commit(repository):
    session_id = fresh_session("pytest-edit-commit-each")
    edited_file = repository / "tools" / "[a].py"
    edited_file.parent.mkdir()
    (repository / "tools" / "a.py").write_text("a peer's file the glob would match")
    git(repository, "add", "--", "tools/a.py")

    for content in ("value = 1", "value = 2"):
        assert edit_through_the_hooks(session_id, edited_file, content) is None
        assert committed_files(repository) == ["tools/[a].py"]
        assert attempt_shell(session_id, UNRELATED_COMMAND) is None

    assert (
        git_output(repository, "log", "-2", "--format=%s").splitlines()
        == ["chore(tools): update [a].py"] * 2
    )
    assert git_output(repository, "status", "--porcelain") == "A  tools/a.py"


def test_a_file_already_holding_uncommitted_changes_is_left_to_the_agent(repository):
    session_id = fresh_session("pytest-edit-commit-peer")
    shared_file = repository / "shared.py"
    edit_through_the_hooks(session_id, shared_file, "original")
    head_before = git_output(repository, "rev-parse", "HEAD")
    shared_file.write_text("a peer's unfinished work")

    skipped = edit_through_the_hooks(session_id, shared_file, "peer work and mine")

    assert str(shared_file) in skipped.additional_context
    assert git_output(repository, "rev-parse", "HEAD") == head_before
    assert attempt_shell(session_id, UNRELATED_COMMAND).decision == "deny"


def test_a_refused_commit_reports_why_and_keeps_the_gate_closed(repository, tmp_path):
    session_id = fresh_session("pytest-edit-commit-refused")
    refusing_hook = tmp_path / "hooks" / "commit-msg"
    refusing_hook.parent.mkdir()
    refusing_hook.write_text("#!/bin/sh\necho not on my watch >&2\nexit 1\n")
    refusing_hook.chmod(0o755)
    let_the_fixture_commit_by_itself(repository, refusing_hook.parent)

    refused = edit_through_the_hooks(session_id, repository / "a.py", "value = 1")

    assert "not on my watch" in refused.additional_context
    assert attempt_shell(session_id, UNRELATED_COMMAND).decision == "deny"


def test_an_edit_commits_in_the_submodule_that_owns_the_file(repository, tmp_path):
    session_id = fresh_session("pytest-edit-commit-submodule")
    submodule = add_submodule(tmp_path, repository)
    let_the_fixture_commit_by_itself(submodule)

    assert edit_through_the_hooks(session_id, submodule / "feature.md", "new") is None

    assert git_output(submodule, "log", "-1", "--format=%s") == (
        "docs(nested): update feature.md"
    )


def test_sessions_editing_at_once_each_get_their_commit(repository):
    def edit_as(index):
        return edit_through_the_hooks(
            fresh_session(f"pytest-edit-commit-parallel-{index}"),
            repository / f"file-{index}.py",
            "value = 1",
        )

    with ThreadPoolExecutor(max_workers=6) as executor:
        assert list(executor.map(edit_as, range(6))) == [None] * 6

    assert git_output(repository, "rev-list", "--count", "HEAD") == "7"
    assert git_output(repository, "status", "--porcelain") == ""


def test_parallel_calls_cannot_slip_past_a_pending_write(tmp_path):
    session_id = "pytest-write-gate-parallel"
    session_with_an_uncommitted_write(tmp_path, session_id)

    with ThreadPoolExecutor(max_workers=8) as executor:
        outcomes = executor.map(
            lambda _: attempt_shell(session_id, UNRELATED_COMMAND), range(40)
        )
        assert all(outcome and outcome.decision == "deny" for outcome in outcomes)


def test_a_failing_git_status_keeps_the_write_recorded(tmp_path):
    session_id = "pytest-write-gate-broken-git"
    repository, _ = session_with_an_uncommitted_write(tmp_path, session_id)
    head_file = repository / ".git" / "HEAD"
    intact_head = head_file.read_text()

    head_file.write_text("broken")
    with pytest.raises(subprocess.CalledProcessError):
        attempt_shell(session_id, UNRELATED_COMMAND)

    head_file.write_text(intact_head)
    assert attempt_shell(session_id, UNRELATED_COMMAND).decision == "deny"

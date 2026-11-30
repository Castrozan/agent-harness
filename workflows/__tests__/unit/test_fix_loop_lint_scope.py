import subprocess
from pathlib import Path

import pytest

from fix_loop_checkout import LintScope, lint_scope

GIT_TIMEOUT_SECONDS = 60


def git(directory: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", "-C", str(directory), *arguments],
        capture_output=True,
        text=True,
        check=True,
        timeout=GIT_TIMEOUT_SECONDS,
    ).stdout


@pytest.fixture
def superproject(tmp_path, monkeypatch) -> Path:
    configuration = tmp_path / "gitconfig"
    configuration.write_text(
        "[user]\n\tname = fixture\n\temail = fixture@example.invalid\n"
        '[protocol "file"]\n\tallow = always\n'
    )
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(configuration))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    module_origin, superproject = tmp_path / "module-origin", tmp_path / "superproject"
    for repository in (module_origin, superproject):
        git(tmp_path, "init", "-q", "-b", "main", str(repository))
    git(module_origin, "commit", "-q", "--allow-empty", "-m", "feat: start")
    git(superproject, "submodule", "-q", "add", str(module_origin), "module")
    return superproject.resolve()


def test_a_plain_checkout_lints_from_its_own_root(superproject):
    assert lint_scope(superproject) == LintScope(superproject, "")


@pytest.mark.parametrize("worktree", ["", ".worktrees/fix"])
def test_a_submodule_checkout_lints_from_its_superproject(superproject, worktree):
    root = superproject / "module" / worktree
    if worktree:
        git(superproject / "module", "worktree", "add", "-q", "-b", "fix", str(root))
    expected_prefix = Path("module", worktree).as_posix() + "/"
    assert lint_scope(root) == LintScope(superproject, expected_prefix)

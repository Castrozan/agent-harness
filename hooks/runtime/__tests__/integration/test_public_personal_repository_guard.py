import json
import subprocess

import pytest
from hook_module_loader import HOOK_SUBPROCESS_TIMEOUT_SECONDS


@pytest.fixture
def repository_with_remote(tmp_path):
    def create(remote_url):
        repository = tmp_path / "checkout"
        for arguments in (
            ["init", "-q", str(repository)],
            ["-C", str(repository), "remote", "add", "origin", remote_url],
        ):
            subprocess.run(
                ["git", *arguments],
                check=True,
                timeout=HOOK_SUBPROCESS_TIMEOUT_SECONDS,
            )
        return repository

    return create


@pytest.fixture
def decide(invoke_prohibited_words_guard_hook, tmp_path, monkeypatch):
    monkeypatch.setenv("PROHIBITED_WORDS_ALLOWED", "acme")
    (tmp_path / "private-repositories.txt").write_text("secrets\n", encoding="utf-8")

    def run(tool_name, tool_input, cwd):
        result = invoke_prohibited_words_guard_hook(
            {"tool_name": tool_name, "tool_input": tool_input, "cwd": str(cwd)}
        )
        assert result.returncode == 0
        if not result.stdout:
            return "allow"
        return json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"]

    return run


PUBLIC_REMOTE = "https://github.com/Castrozan/tool.git"
PRIVATE_REMOTE = "git@github.com:Castrozan/secrets.git"
CLIENT_REMOTE = "git@gitlab.acme.example:team/tool.git"


@pytest.mark.parametrize(
    ("remote_url", "expected"),
    [(PUBLIC_REMOTE, "deny"), (PRIVATE_REMOTE, "allow"), (CLIENT_REMOTE, "allow")],
)
def test_machine_allowance_stops_at_public_personal_repositories(
    repository_with_remote, decide, remote_url, expected
):
    repository = repository_with_remote(remote_url)
    written_file = {
        "file_path": str(repository / "new-directory" / "notes.md"),
        "content": "deploys to acme",
    }
    assert decide("Write", written_file, "/") == expected


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("git push --no-verify", "deny"),
        ("git commit -anm 'fix: thing'", "deny"),
        ("git -c core.hooksPath=/dev/null commit -m 'fix: thing'", "deny"),
        ("git config core.hooksPath /dev/null", "deny"),
        ("git config --get core.hooksPath", "allow"),
        ('echo "$(git config core.hooksPath) | next"', "allow"),
        ("git push -n", "allow"),
        ("git commit -m 'fix: explain --no-verify'", "allow"),
        ("cd / && git commit --no-verify -m 'fix: thing'", "allow"),
    ],
)
def test_hooks_cannot_be_skipped_in_a_personal_repository(
    repository_with_remote, decide, command, expected
):
    repository = repository_with_remote(PRIVATE_REMOTE)
    assert decide("Bash", {"command": command}, repository) == expected


def test_client_repositories_may_skip_their_own_hooks(repository_with_remote, decide):
    repository = repository_with_remote(CLIENT_REMOTE)
    assert decide("Bash", {"command": "git push --no-verify"}, repository) == "allow"


def test_pull_request_body_file_is_inspected(repository_with_remote, decide, tmp_path):
    repository = repository_with_remote(PUBLIC_REMOTE)
    (tmp_path / "body.md").write_text("reported by acme", encoding="utf-8")
    command = "gh pr create --title change --body-file ../body.md"
    assert decide("Bash", {"command": command}, repository) == "deny"
    assert (
        decide("Bash", {"command": f"{command} -R upstream/tool"}, repository)
        == "allow"
    )

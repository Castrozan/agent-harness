import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from dotfiles_write_gate_scenario import (  # noqa: E402
    UNRELATED_COMMAND,
    after_shell_command,
    attempt_shell,
    dotfiles_write_ledger,
    fresh_session,
    make_dotfiles_repository,
    record_write_of,
)


def test_a_shell_made_write_is_recorded_once_its_command_returns(tmp_path):
    session_id = fresh_session("pytest-write-gate-shell")
    peer_session_id = fresh_session("pytest-write-gate-shell-peer")
    repository = make_dotfiles_repository(tmp_path / "repo")
    (repository / "older.txt").write_text("dirt from before this command")
    os.utime(repository / "older.txt", (0, 0))
    assert attempt_shell(session_id, "sed -i s/a/b/ generated.txt") is None

    shell_made_file = repository / "generated.txt"
    shell_made_file.write_text("made by the command")
    peer_file = repository / "peer.txt"
    peer_file.write_text("a peer edited this meanwhile")
    record_write_of(peer_session_id, peer_file)

    notice = after_shell_command(session_id, repository)
    assert notice.decision == "block"
    assert str(shell_made_file) in notice.reason
    assert "older.txt" not in notice.reason and "peer.txt" not in notice.reason
    assert attempt_shell(session_id, UNRELATED_COMMAND).decision == "deny"

    os.remove(shell_made_file)
    assert after_shell_command(session_id, repository) is None
    dotfiles_write_ledger.read_and_clear_dotfiles_writes(peer_session_id)

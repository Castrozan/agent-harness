from types import SimpleNamespace
from unittest.mock import Mock

import supervised_session_card
import supervised_session_prompt_card_handler
import supervised_session_stop_card_handler

SESSION = "0f3c-session"


def test_the_card_reaches_only_the_session_that_owns_a_supervised_run(
    monkeypatch, tmp_path
):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    run_command = Mock(return_value=SimpleNamespace(returncode=0, stdout="CARD\n"))
    monkeypatch.setattr(supervised_session_card.subprocess, "run", run_command)
    monkeypatch.setattr(
        supervised_session_card.shutil, "which", lambda name: f"/bin/{name}"
    )
    stop = {"hook_event_name": "Stop", "session_id": SESSION}

    assert supervised_session_stop_card_handler.handle(stop) is None
    assert (
        supervised_session_stop_card_handler.handle({**stop, "session_id": "../x"})
        is None
    )
    run_command.assert_not_called()

    (tmp_path / "dotfiles" / "supervised-session" / SESSION).mkdir(parents=True)
    subagent_stop = {**stop, "hook_event_name": "SubagentStop"}
    assert supervised_session_stop_card_handler.handle(subagent_stop) is None
    assert supervised_session_stop_card_handler.handle(stop).system_message == "\nCARD"
    assert run_command.call_args.args[0] == [
        "/bin/dotfiles-session",
        "--session",
        SESSION,
        "card",
        "--once-when-finished",
    ]
    prompt = {"hook_event_name": "UserPromptSubmit", "session_id": SESSION}
    injected = supervised_session_prompt_card_handler.handle(prompt)
    assert injected.additional_context.endswith("CARD")
    assert run_command.call_args.args[0][-2:] == ["card", "--while-running"]

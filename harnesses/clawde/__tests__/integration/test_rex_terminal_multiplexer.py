import pytest

from fake_rex_server import FakeRexServer


def rex_fleet():
    return (
        FakeRexServer()
        .with_block(
            "block:live",
            "Orchestrator",
            "claude-code",
            owner_pid=10,
            foreground_pid=10,
            cwd="/repo",
            resume_command=["claude", "--resume", "session-uuid"],
        )
        .with_block(
            "block:exited", "Shell", "claude-code", owner_pid=11, foreground_pid=12
        )
        .with_block(
            "block:unnamed",
            "Window 0123abcd",
            "codex",
            owner_pid=13,
            foreground_pid=13,
            cwd="/work/dotfiles",
        )
        .with_block("block:plain", "Logs", foreground_pid=14)
    )


def test_rex_offers_only_blocks_whose_agent_owns_the_foreground(
    transport_package, monkeypatch
):
    multiplexer = rex_fleet().install_into(transport_package, monkeypatch)

    panes = multiplexer.discover_agent_panes()

    assert {
        (
            pane.pane_id,
            pane.peer_label,
            pane.harness,
            pane.session_identifier,
            pane.working_directory,
        )
        for pane in panes
    } == {
        ("block:live", "Orchestrator", "claude", "session-uuid", "/repo"),
        ("block:unnamed", None, "codex", None, "/work/dotfiles"),
    }


def test_rex_events_keep_agent_state_current_without_asking_rex_again(
    transport_package, monkeypatch
):
    rex = rex_fleet()
    multiplexer = rex.install_into(transport_package, monkeypatch)
    multiplexer.discover_agent_panes()
    calls_after_the_first_discovery = len(rex.invocations)

    working = {**rex.blocks["block:live"]["record"], "state": "working"}
    rex.emit_block_event(
        "block:live", "program_status_changed", {"id": "", "record": working}
    )
    rex.emit_block_event(
        "block:live", "program_status_removed", {"ids": ["background-task"]}
    )
    state_after_a_background_task_ended = multiplexer.read_agent_state("block:live")
    rex.emit_block_event("block:unnamed", "program_status_removed", {"ids": [""]})
    rex.emit_block_event("block:live", "process_changed", {"foreground": {"pid": 99}})

    assert state_after_a_background_task_ended.agent_status == "working"
    assert state_after_a_background_task_ended.harness == "claude"
    assert multiplexer.read_agent_state("block:unnamed").harness is None
    assert multiplexer.read_agent_state("block:live").harness is None
    assert "block:live" not in {
        pane.pane_id for pane in multiplexer.discover_agent_panes()
    }
    assert len(rex.invocations) == calls_after_the_first_discovery


def test_a_turn_starting_while_rex_reads_a_new_block_is_not_lost(
    transport_package, monkeypatch
):
    rex = rex_fleet()
    multiplexer = rex.install_into(transport_package, monkeypatch)
    multiplexer.discover_agent_panes()
    rex.with_block(
        "block:late", "Late", "codex", owner_pid=20, foreground_pid=20, cwd="/late"
    )

    def start_a_turn_right_after_the_first_read(block_id, method):
        if (block_id, method) != ("block:late", "program_status"):
            return
        rex.on_block_method = None
        working = {**rex.blocks["block:late"]["record"], "state": "working"}
        rex.blocks["block:late"]["record"] = working
        rex.emit_block_event(
            "block:late", "program_status_changed", {"id": "", "record": working}
        )

    rex.on_block_method = start_a_turn_right_after_the_first_read
    rex.emit_window_event()
    multiplexer.discover_agent_panes()

    assert multiplexer.read_agent_state("block:late").agent_status == "working"


def test_an_agent_moved_to_another_rex_session_stays_identified_and_reachable(
    transport_package, monkeypatch
):
    rex = rex_fleet()
    multiplexer = rex.install_into(transport_package, monkeypatch)
    multiplexer.discover_agent_panes()

    rex.blocks["block:live"]["session_id"] = "session:destination"
    rex.emit_window_event()
    multiplexer.discover_agent_panes()
    rex.emit_block_event("block:live", "program_resume_changed", {})
    identifiers = {
        pane.pane_id: pane.session_identifier
        for pane in multiplexer.discover_agent_panes()
    }
    working = {**rex.blocks["block:live"]["record"], "state": "working"}
    rex.on_enter = lambda: rex.emit_block_event(
        "block:live", "program_status_changed", {"id": "", "record": working}
    )
    multiplexer.submit_prompt("block:live", "peer work")

    assert identifiers["block:live"] == "session-uuid"
    assert rex.terminal_input == [("paste", "peer work"), ("key", "ctrl+enter")]


@pytest.mark.parametrize("agent_takes_the_prompt", [True, False])
def test_rex_prompt_delivery_is_confirmed_only_by_the_turn_it_starts(
    transport_package, monkeypatch, agent_takes_the_prompt
):
    rex = rex_fleet()
    multiplexer = rex.install_into(transport_package, monkeypatch)
    multiplexer.discover_agent_panes()
    monkeypatch.setattr(
        transport_package.rex, "PROMPT_DELIVERY_OBSERVATION_SECONDS", 0.05
    )
    working = {**rex.blocks["block:live"]["record"], "state": "working"}
    if agent_takes_the_prompt:
        rex.on_enter = lambda: rex.emit_block_event(
            "block:live", "program_status_changed", {"id": "", "record": working}
        )

    if agent_takes_the_prompt:
        multiplexer.submit_prompt("block:live", "peer work")
    else:
        with pytest.raises(RuntimeError, match="agent_prompt_stalled"):
            multiplexer.submit_prompt("block:live", "peer work")

    assert rex.terminal_input == [("paste", "peer work"), ("key", "ctrl+enter")]

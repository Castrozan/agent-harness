from __future__ import annotations

import abc
import dataclasses


class PromptUnconfirmed(RuntimeError):
    pass


class TypingUnconfirmed(PromptUnconfirmed):
    pass


@dataclasses.dataclass(frozen=True)
class AgentPane:
    multiplexer: TerminalMultiplexer
    pane_id: str
    peer_label: str | None
    harness: str
    agent_status: str | None
    working_directory: str | None
    session_identifier: str | None = None


@dataclasses.dataclass(frozen=True)
class PaneAgentState:
    harness: str | None
    agent_status: str | None
    turn_ended_at_epoch_seconds: float | None = None


class TerminalMultiplexer(abc.ABC):
    transport_name: str

    @abc.abstractmethod
    def discover_agent_panes(self) -> list[AgentPane]: ...

    @abc.abstractmethod
    def read_agent_state(self, pane_id: str) -> PaneAgentState | None: ...

    @abc.abstractmethod
    def capture_recent_text(self, pane_id: str, line_count: int) -> str: ...

    @abc.abstractmethod
    def capture_visible_styled_screen(self, pane_id: str) -> str: ...

    @abc.abstractmethod
    def submit_prompt(self, pane_id: str, content: str) -> None: ...

    @abc.abstractmethod
    def press_submit(self, pane_id: str) -> None: ...

    @abc.abstractmethod
    def send_interrupt(self, pane_id: str) -> None: ...

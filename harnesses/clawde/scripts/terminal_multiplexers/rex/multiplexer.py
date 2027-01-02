import re
import time

from ... import claude_session
from ..port import (
    AgentPane,
    PaneAgentState,
    PromptUnconfirmed,
    TerminalMultiplexer,
    TypingUnconfirmed,
)
from . import command
from .block_cache import RexTerminalBlockCache
from .event_stream import RexEventStream
from .terminal_block import RexTerminalBlock

PROGRAM_STATES_THAT_CONFIRM_A_DELIVERED_PROMPT = frozenset({"working", "blocked"})
PROMPT_DELIVERY_OBSERVATION_SECONDS = 2.0
SECONDS_BETWEEN_LOOKS_FOR_A_TAKEN_PROMPT = 0.05
IMMEDIATE_SUBMIT_KEYS = {"claude": "ctrl+enter"}
CAPTURE_TAIL_BYTE_BUDGET = 65536
CURSOR_FORWARD_SEQUENCE_PATTERN = re.compile(r"\x1b\[(\d*)C")


def visible_text_with_only_style_sequences(vt_capture: str) -> str:
    expanded = CURSOR_FORWARD_SEQUENCE_PATTERN.sub(
        lambda sequence: " " * int(sequence.group(1) or "1"), vt_capture
    )
    return expanded.replace("\r", "")


class RexMultiplexer(TerminalMultiplexer):
    transport_name = "rex"

    def __init__(self, event_stream_factory=RexEventStream) -> None:
        self._blocks = RexTerminalBlockCache()
        self._event_stream = event_stream_factory(
            self._blocks.apply_event, self._blocks.mark_everything_stale
        )
        self._event_stream_started = False

    def discover_agent_panes(self) -> list[AgentPane]:
        self._bring_the_blocks_up_to_date()
        return [
            AgentPane(
                multiplexer=self,
                pane_id=block.block_id,
                peer_label=block.peer_label(),
                harness=block.harness(),
                agent_status=block.agent_status(),
                working_directory=block.working_directory(),
                session_identifier=block.session_identifier(),
            )
            for block in self._blocks.every_block()
            if block.harness()
        ]

    def read_agent_state(self, pane_id: str) -> PaneAgentState | None:
        self._bring_the_blocks_up_to_date()
        block = self._blocks.block(pane_id)
        if block is None:
            return None
        return PaneAgentState(
            harness=block.harness(),
            agent_status=block.agent_status(),
            turn_ended_at_epoch_seconds=block.turn_ended_at_epoch_seconds(),
        )

    def capture_recent_text(self, pane_id: str, line_count: int) -> str:
        block = self._blocks.block(pane_id)
        if block is None:
            return ""
        capture = self._capture_tail(
            block, {"format": "text", "unwrap": True, "trim": True}
        )
        return "\n".join((capture or "").splitlines()[-line_count:])

    def capture_visible_styled_screen(self, pane_id: str) -> str:
        block = self._blocks.block(pane_id)
        capture = None if block is None else self._capture_tail(block, {"format": "vt"})
        if capture is None:
            raise RuntimeError("rex_capture_failed")
        return visible_text_with_only_style_sequences(capture)

    def submit_prompt(self, pane_id: str, content: str) -> None:
        block = self._block_or_raise(pane_id)
        paste = {"type": "paste", "payload": {"text": content}}
        if (
            command.call_rex_api(
                "block.event",
                block.session_id,
                {"session_id": block.session_id, "block_id": pane_id, "event": paste},
            )
            is None
        ):
            raise TypingUnconfirmed("rex_paste_failed")
        self.press_submit(pane_id)

    def press_submit(self, pane_id: str) -> None:
        block = self._block_or_raise(pane_id)
        submit_key = IMMEDIATE_SUBMIT_KEYS.get(block.harness(), "enter")
        record_before = block.claude_session_record()
        if command.run_rex_command(["send-key", "-b", pane_id, submit_key]).returncode:
            raise PromptUnconfirmed("rex_enter_failed")
        if claude_session.turn_is_over(record_before):
            prompt_was_taken = self._claude_takes_a_prompt(block, record_before)
        else:
            prompt_was_taken = self._blocks.wait_for_program_state(
                pane_id,
                PROGRAM_STATES_THAT_CONFIRM_A_DELIVERED_PROMPT,
                PROMPT_DELIVERY_OBSERVATION_SECONDS,
            )
        if not prompt_was_taken:
            raise PromptUnconfirmed("agent_prompt_stalled")

    @staticmethod
    def _claude_takes_a_prompt(block: RexTerminalBlock, record_before: dict) -> bool:
        deadline = time.monotonic() + PROMPT_DELIVERY_OBSERVATION_SECONDS
        while time.monotonic() < deadline:
            if claude_session.a_prompt_was_taken_since(
                record_before, block.claude_session_record()
            ):
                return True
            time.sleep(SECONDS_BETWEEN_LOOKS_FOR_A_TAKEN_PROMPT)
        return False

    def _block_or_raise(self, pane_id: str) -> RexTerminalBlock:
        block = self._blocks.block(pane_id)
        if block is None:
            raise RuntimeError("rex_block_not_found")
        return block

    def send_interrupt(self, pane_id: str) -> None:
        command.run_rex_command(["send-key", "-b", pane_id, "ctrl+c"])

    def _bring_the_blocks_up_to_date(self) -> None:
        if not self._event_stream_started:
            self._event_stream_started = True
            self._event_stream.start()
        self._blocks.bring_up_to_date()

    @staticmethod
    def _capture_tail(block: RexTerminalBlock, format_arguments: dict) -> str | None:
        first_part = command.call_block_method(
            block.session_id,
            block.block_id,
            "format",
            {**format_arguments, "max_bytes": CAPTURE_TAIL_BYTE_BUDGET},
        )
        if first_part is None:
            return None
        if first_part.get("id") is None:
            return first_part.get("content", "")
        return RexMultiplexer._read_blob_tail(block, first_part)

    @staticmethod
    def _read_blob_tail(block: RexTerminalBlock, first_part: dict) -> str | None:
        tail = command.call_block_method(
            block.session_id,
            block.block_id,
            "blob_read",
            {
                "id": first_part["id"],
                "offset": max(
                    0, int(first_part.get("total") or 0) - CAPTURE_TAIL_BYTE_BUDGET
                ),
                "max_bytes": CAPTURE_TAIL_BYTE_BUDGET,
            },
        )
        return None if tail is None else tail.get("data", "").split("\n", 1)[-1]

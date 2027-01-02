import re
import time

from ..prompt_adapter import STATUS_DURING_A_TURN, PromptAdapter
from ..terminal_multiplexers.port import TerminalMultiplexer
from .base import (
    AgentBackend,
    AgentBusyError,
    BackendObservation,
    PromptNotSubmitted,
)
from .meaningful_line_tracking import MeaningfulLineTracker

PANE_CAPTURE_LINE_COUNT = 200
SECONDS_BETWEEN_SCREEN_READS_DURING_A_TURN = 10.0
SECONDS_BETWEEN_TRIES_AT_AN_OCCUPIED_INPUT_LINE = 10.0
AGENT_STATUSES_THAT_MEAN_THE_TURN_IS_STILL_RUNNING = frozenset({"working", "blocked"})
AGENT_STATUSES_THAT_MEAN_THE_TURN_HAS_ENDED = frozenset({"idle", "done"})


def agent_status_means_the_agent_is_busy(agent_status) -> bool | None:
    if agent_status in AGENT_STATUSES_THAT_MEAN_THE_TURN_IS_STILL_RUNNING:
        return True
    if agent_status in AGENT_STATUSES_THAT_MEAN_THE_TURN_HAS_ENDED:
        return False
    return None


class AttachedAgentBackend(AgentBackend):
    def __init__(
        self,
        multiplexer: TerminalMultiplexer,
        pane_id: str,
        meaningful_line_pattern: re.Pattern | None = None,
    ) -> None:
        self._multiplexer = multiplexer
        self._pane_id = pane_id
        self._prompt_adapter = PromptAdapter(multiplexer, pane_id)
        self._meaningful_line_tracker = MeaningfulLineTracker(meaningful_line_pattern)
        self._last_activity_at_epoch_seconds = time.time()
        self._read_the_screen_at_monotonic_seconds = float("-inf")
        self._found_the_input_line_occupied_at_monotonic_seconds = float("-inf")

    def start(self) -> None:
        self._meaningful_line_tracker.adopt_capture_as_baseline(
            self._capture_agent_pane_text()
        )

    def send_input_text(self, text: str, type_before_epoch_seconds: float) -> None:
        self._submit_from_a_fresh_baseline(
            self._prompt_adapter.submit, text, type_before_epoch_seconds
        )

    def send_input_text_when_idle(self, text: str) -> None:
        if not self.takes_input_now(during_a_turn=False):
            raise AgentBusyError("target_busy")
        self._submit_to_an_empty_input_line(self._prompt_adapter.submit_when_idle, text)

    def send_input_text_during_a_turn(self, text: str) -> None:
        if not self.takes_input_now(during_a_turn=True):
            raise AgentBusyError("target_busy")
        self._submit_to_an_empty_input_line(
            self._prompt_adapter.submit, text, float("inf")
        )

    def takes_input_now(self, during_a_turn: bool) -> bool:
        agent_state = self._multiplexer.read_agent_state(self._pane_id)
        if agent_state is None or self._found_the_input_line_occupied_recently():
            return False
        if during_a_turn and agent_state.agent_status == STATUS_DURING_A_TURN:
            return True
        return agent_status_means_the_agent_is_busy(agent_state.agent_status) is False

    def why_it_takes_no_input(self) -> str:
        agent_state = self._multiplexer.read_agent_state(self._pane_id)
        if agent_state is None or agent_state.agent_status is None:
            return "its state cannot be read"
        if agent_state.agent_status == STATUS_DURING_A_TURN:
            return "it is in a turn, and gets it when that turn ends"
        if agent_status_means_the_agent_is_busy(agent_state.agent_status):
            return "it has a question open for its user, and gets it after the answer"
        if self._found_the_input_line_occupied_recently():
            return "unsent text stands in its input line, and it gets it after that"
        return "it is free and gets it in a moment"

    def observe(self) -> BackendObservation:
        agent_state = self._multiplexer.read_agent_state(self._pane_id)
        if agent_state is None:
            return BackendObservation(
                raw_output_since_last_call="",
                is_alive=False,
                last_activity_at_epoch_seconds=self._last_activity_at_epoch_seconds,
            )
        capture_difference = (
            self._meaningful_line_tracker.difference_since_the_previous_capture(
                self._capture_agent_pane_text()
            )
        )
        if capture_difference.the_pane_produced_something_new:
            self._last_activity_at_epoch_seconds = time.time()
        return BackendObservation(
            raw_output_since_last_call="\n".join(capture_difference.settled_lines),
            is_alive=agent_state.harness is not None,
            last_activity_at_epoch_seconds=self._last_activity_at_epoch_seconds,
            agent_is_busy=agent_status_means_the_agent_is_busy(
                agent_state.agent_status
            ),
            turn_ended_at_epoch_seconds=agent_state.turn_ended_at_epoch_seconds,
        )

    def observe_sparingly(self) -> BackendObservation:
        agent_state = self._multiplexer.read_agent_state(self._pane_id)
        if (
            agent_state is None
            or not agent_status_means_the_agent_is_busy(agent_state.agent_status)
            or not self._read_the_screen_recently()
        ):
            return self.observe()
        return BackendObservation(
            raw_output_since_last_call="",
            is_alive=agent_state.harness is not None,
            last_activity_at_epoch_seconds=self._last_activity_at_epoch_seconds,
            agent_is_busy=True,
        )

    def cancel_gracefully(self) -> None:
        self._multiplexer.send_interrupt(self._pane_id)

    def stop(self) -> None:
        self._meaningful_line_tracker.forget_everything_observed_so_far()

    def _submit_from_a_fresh_baseline(self, submit, *submission) -> None:
        self._meaningful_line_tracker.adopt_capture_as_baseline(
            self._capture_agent_pane_text()
        )
        submit(*submission)
        self._last_activity_at_epoch_seconds = time.time()

    def _submit_to_an_empty_input_line(self, submit, *submission) -> None:
        try:
            self._submit_from_a_fresh_baseline(submit, *submission)
        except PromptNotSubmitted:
            self._found_the_input_line_occupied_at_monotonic_seconds = time.monotonic()
            raise

    def _read_the_screen_recently(self) -> bool:
        return (
            time.monotonic() - self._read_the_screen_at_monotonic_seconds
            < SECONDS_BETWEEN_SCREEN_READS_DURING_A_TURN
        )

    def _found_the_input_line_occupied_recently(self) -> bool:
        return (
            time.monotonic() - self._found_the_input_line_occupied_at_monotonic_seconds
            < SECONDS_BETWEEN_TRIES_AT_AN_OCCUPIED_INPUT_LINE
        )

    def _capture_agent_pane_text(self) -> str:
        self._read_the_screen_at_monotonic_seconds = time.monotonic()
        return self._multiplexer.capture_recent_text(
            self._pane_id, PANE_CAPTURE_LINE_COUNT
        )

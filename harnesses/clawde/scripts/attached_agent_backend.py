import re
import time

from ..prompt_adapter import PromptAdapter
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
        agent_state = self._multiplexer.read_agent_state(self._pane_id)
        if (
            agent_state is None
            or agent_status_means_the_agent_is_busy(agent_state.agent_status)
            is not False
            or self._found_the_input_line_occupied_recently()
        ):
            raise AgentBusyError("target_busy")
        try:
            self._submit_from_a_fresh_baseline(
                self._prompt_adapter.submit_when_idle, text
            )
        except PromptNotSubmitted:
            self._found_the_input_line_occupied_at_monotonic_seconds = time.monotonic()
            raise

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

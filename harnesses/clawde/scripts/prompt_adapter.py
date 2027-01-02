import re
import time

from .backends.base import AgentBusyError, PromptNotSubmitted
from .terminal_multiplexers.port import (
    PromptUnconfirmed,
    TerminalMultiplexer,
    TypingUnconfirmed,
)

ANSI_STYLE_PATTERN = re.compile(r"\x1b\[([0-9;]*)m")
CLAUDE_BORDER_PATTERN = re.compile(r"─{3,}")
CLAUDE_NAMED_BORDER_PATTERN = re.compile(r"─{3,} [^─\r\n]+ ─+")
CLAUDE_PASTE_PATTERN = re.compile(r"\[Pastedtext#\d+(?:\+(\d+)lines)?\]")
PROMPT_PREFIXES = {"codex": "›", "claude": "❯", "opencode": ">"}
STATUS_DURING_A_TURN = "working"
STATUSES_BETWEEN_TURNS = frozenset({"idle", "done"})
STATUSES_THAT_TAKE_INPUT = STATUSES_BETWEEN_TURNS | {STATUS_DURING_A_TURN}
FURTHER_PRESSES_OF_THE_SUBMIT_KEY = 3


def styled_characters(line: str) -> list[tuple[str, bool]]:
    characters = []
    is_dim = False
    previous_end = 0
    for style in ANSI_STYLE_PATTERN.finditer(line):
        characters.extend(
            (character, is_dim) for character in line[previous_end : style.start()]
        )
        is_dim = _dim_after_style(is_dim, style.group(1))
        previous_end = style.end()
    characters.extend((character, is_dim) for character in line[previous_end:])
    return characters


def _dim_after_style(is_dim, encoded_parameters):
    parameters = iter(int(value or "0") for value in encoded_parameters.split(";"))
    for parameter in parameters:
        if parameter in {38, 48, 58}:
            _consume_color_parameters(parameters)
            continue
        is_dim = _dim_for_parameter(is_dim, parameter)
    return is_dim


def _consume_color_parameters(parameters):
    color_mode = next(parameters, None)
    for _ in range(3 if color_mode == 2 else 1):
        next(parameters, None)


def _dim_for_parameter(is_dim, parameter):
    if parameter in {0, 22}:
        return False
    if parameter == 2:
        return True
    return is_dim


def composer_is_observably_empty(capture: str, harness: str) -> bool:
    prefix = PROMPT_PREFIXES.get(harness)
    if prefix is None:
        return False
    rows = [styled_characters(line) for line in capture.splitlines()]
    prompt_index = _last_prompt_index(rows, prefix)
    if prompt_index is None:
        return False
    return _prompt_content_is_empty(
        rows[prompt_index], prefix, harness
    ) and _prompt_has_empty_boundaries(rows, prompt_index, harness)


def claude_composer_holds_only(capture: str, content: str) -> bool:
    rows = [styled_characters(line) for line in capture.splitlines()]
    prompt_index = _last_prompt_index(rows, PROMPT_PREFIXES["claude"])
    if prompt_index is None:
        return False
    held = ""
    for row in rows[prompt_index:]:
        line = "".join(character for character, _ in row if not character.isspace())
        if CLAUDE_BORDER_PATTERN.fullmatch(line):
            return _is_how_claude_shows(
                content, held.removeprefix(PROMPT_PREFIXES["claude"])
            )
        held += line
    return False


def _is_how_claude_shows(content, held):
    paste = CLAUDE_PASTE_PATTERN.fullmatch(held)
    if paste:
        return int(paste.group(1) or 0) == content.count("\n")
    return held == "".join(content.split())


def _prompt_has_empty_boundaries(rows, prompt_index, harness):
    return _prompt_has_blank_neighbors(rows, prompt_index) or (
        harness == "claude" and _prompt_has_claude_borders(rows, prompt_index)
    )


def _last_prompt_index(rows, prefix):
    prompt_rows = [
        index
        for index, row in enumerate(rows)
        if "".join(character for character, _ in row).lstrip().startswith(prefix)
    ]
    return prompt_rows[-1] if prompt_rows else None


def _prompt_content_is_empty(row, prefix, harness):
    text = "".join(character for character, _ in row)
    content = row[text.index(prefix) + len(prefix) :]
    visible_content = _visible_prompt_content(content)
    return (
        not visible_content
        or _is_dim_codex_placeholder(harness, content, visible_content)
        or _is_dim_claude_suggestion(harness, visible_content)
    )


def _visible_prompt_content(content):
    return [(character, dim) for character, dim in content if not character.isspace()]


def _is_dim_claude_suggestion(harness, visible_content):
    return harness == "claude" and all(dim for _, dim in visible_content)


def _is_dim_codex_placeholder(harness, content, visible_content):
    return (
        harness == "codex"
        and "".join(character for character, _ in content).strip()
        == "Ask Codex to do anything"
        and all(dim for _, dim in visible_content)
    )


def _prompt_has_blank_neighbors(rows, prompt_index):
    if prompt_index == 0 or prompt_index + 1 >= len(rows):
        return False
    return _row_is_blank(rows[prompt_index - 1]) and _row_is_blank(
        rows[prompt_index + 1]
    )


def _row_is_blank(row):
    return not any(character.strip() for character, _ in row)


def _prompt_has_claude_borders(rows, prompt_index):
    if prompt_index == 0 or prompt_index + 1 >= len(rows):
        return False
    before = "".join(character for character, _ in rows[prompt_index - 1]).strip()
    after = "".join(character for character, _ in rows[prompt_index + 1]).strip()
    if CLAUDE_BORDER_PATTERN.fullmatch(after) is None:
        return False
    return before == after or CLAUDE_NAMED_BORDER_PATTERN.fullmatch(before) is not None


class PromptAdapter:
    def __init__(self, multiplexer: TerminalMultiplexer, pane_id: str) -> None:
        self._multiplexer = multiplexer
        self._pane_id = pane_id

    def submit(self, content: str, type_before_epoch_seconds: float) -> None:
        self._submit_to_an_agent_in(
            STATUSES_THAT_TAKE_INPUT, content, type_before_epoch_seconds
        )

    def submit_when_idle(self, content: str) -> None:
        self._submit_to_an_agent_in(STATUSES_BETWEEN_TURNS, content)

    def _submit_to_an_agent_in(
        self,
        statuses_that_take_this_input: frozenset[str],
        content: str,
        type_before_epoch_seconds: float = float("inf"),
    ) -> None:
        try:
            harness = self._check_composer_before_input(statuses_that_take_this_input)
            if time.time() > type_before_epoch_seconds:
                raise RuntimeError("too_late_to_type")
        except AgentBusyError:
            raise
        except Exception as error:
            raise PromptNotSubmitted(str(error)) from error
        try:
            self._multiplexer.submit_prompt(self._pane_id, content)
        except TypingUnconfirmed:
            self._finish_submitting(harness, content, submit_was_pressed=False)
        except PromptUnconfirmed:
            self._finish_submitting(harness, content, submit_was_pressed=True)

    def _finish_submitting(
        self, harness: str, content: str, submit_was_pressed: bool
    ) -> None:
        for presses_left in range(FURTHER_PRESSES_OF_THE_SUBMIT_KEY, -1, -1):
            try:
                capture = self._multiplexer.capture_visible_styled_screen(self._pane_id)
            except RuntimeError:
                continue
            if composer_is_observably_empty(capture, harness):
                if submit_was_pressed:
                    return
                raise PromptNotSubmitted("text_never_arrived")
            if (
                not presses_left
                or harness != "claude"
                or not claude_composer_holds_only(capture, content)
            ):
                break
            submit_was_pressed = True
            try:
                return self._multiplexer.press_submit(self._pane_id)
            except PromptUnconfirmed:
                continue
        raise PromptUnconfirmed("agent_prompt_stalled")

    def _check_composer_before_input(
        self, statuses_that_take_this_input: frozenset[str]
    ) -> str:
        harness = self._ready_harness(statuses_that_take_this_input)
        capture = self._multiplexer.capture_visible_styled_screen(self._pane_id)
        if not composer_is_observably_empty(capture, harness):
            raise RuntimeError(
                "composer_occupied_or_unrecognized; use notify for coordination"
            )
        if self._ready_harness(statuses_that_take_this_input) != harness:
            raise RuntimeError("agent_changed_before_submission")
        return harness

    def _ready_harness(
        self, statuses_that_take_this_input: frozenset[str]
    ) -> str | None:
        agent_state = self._multiplexer.read_agent_state(self._pane_id)
        if agent_state is None:
            raise RuntimeError("agent_pane_vanished")
        if agent_state.agent_status in statuses_that_take_this_input:
            return agent_state.harness
        if agent_state.agent_status == STATUS_DURING_A_TURN:
            raise AgentBusyError("target_busy")
        raise RuntimeError("agent_blocked_or_not_ready")

from __future__ import annotations

import re

from shell_command_segment_scanning import (
    HEREDOC_OPENER_PATTERN,
    command_basename,
    segment_bounds_containing_offset,
    tokens_after_leading_variable_assignments,
)
from shell_command_wrappers import words_after_command_wrappers
from shell_heredoc_body import heredoc_body_bounds_after_opener

PYTHON_INTERPRETER_PATTERN = re.compile(r"python(?:3(?:\.\d+)?)?")
SHORTEST_POLLING_SLEEP_SECONDS = 1.0


def _called_name(call):
    return getattr(call.func, "attr", None) or getattr(call.func, "id", None)


def _sleep_calls_inside(loop):
    import ast

    for node in ast.walk(loop):
        if not isinstance(node, ast.Call) or len(node.args) != 1:
            continue
        if _called_name(node) == "sleep":
            yield node.args[0]


def _constant_seconds(duration):
    value = getattr(duration, "value", None)
    return float(value) if isinstance(value, (int, float)) else None


def python_program_polling_sleeps(program_text):
    if "while" not in program_text or "sleep" not in program_text:
        return []
    import ast

    try:
        program = ast.parse(program_text)
    except (SyntaxError, ValueError):
        return []
    sleeps = [
        _constant_seconds(duration)
        for loop in ast.walk(program)
        if isinstance(loop, ast.While)
        for duration in _sleep_calls_inside(loop)
    ]
    return [
        seconds
        for seconds in sleeps
        if seconds is None or seconds >= SHORTEST_POLLING_SLEEP_SECONDS
    ]


def _runs_python_from_standard_input(command_text, opener_start):
    segment_start, _segment_end = segment_bounds_containing_offset(
        command_text, opener_start
    )
    words = words_after_command_wrappers(
        tokens_after_leading_variable_assignments(
            command_text[segment_start:opener_start]
        )
    )
    if not words or not PYTHON_INTERPRETER_PATTERN.fullmatch(
        command_basename(words[0])
    ):
        return False
    arguments = words[1:]
    first_operand = next(
        (word for word in arguments if word == "-" or not word.startswith("-")), "-"
    )
    return first_operand == "-" and not {"-c", "-m"}.intersection(arguments)


def python_programs_in_heredocs(command_text):
    programs = []
    scanned_to = 0
    for opener in HEREDOC_OPENER_PATTERN.finditer(command_text):
        if opener.start() < scanned_to:
            continue
        bounds = heredoc_body_bounds_after_opener(
            command_text, opener.end(), opener.group(2)
        )
        if bounds is None:
            continue
        if _runs_python_from_standard_input(command_text, opener.start()):
            programs.append(command_text[bounds[0] : bounds[1]])
        scanned_to = bounds[1]
    return programs

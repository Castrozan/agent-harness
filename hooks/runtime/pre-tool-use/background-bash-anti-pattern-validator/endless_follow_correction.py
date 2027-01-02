from __future__ import annotations

import re

from shell_command_wrappers import words_after_command_wrappers
from shell_data_heredoc_bodies import shell_text_outside_data_heredoc_bodies
from shell_delay_durations import inline_program_after_option
from shell_remote_commands import script_ssh_runs_remotely
from shell_simple_commands import simple_commands_in

SHELL_NAMES = frozenset({"bash", "sh", "zsh", "dash", "ksh"})
FOLLOW_OPTION_PATTERN = re.compile(r"--follow(=\w+)?|-\w*[fF]\w*")
WRITTEN_FOLLOW_OPTION_PATTERN = re.compile(
    rf"(?P<space>[ \t]+)(?P<option>{FOLLOW_OPTION_PATTERN.pattern})(?=\s|$)"
)
WAITS_FOR_A_PROCESS = "--pid"
FILE_NOTHING_IS_WRITTEN_TO = "/dev/null"
ENDING_COMMAND_PATTERN = re.compile(
    r"\bhead\b|\bgrep\b[^|;&\n]*\s(-\w*[mq]|--max-count|--quiet)|\bsed\b[^|;&\n]*q"
    r"|\b(exit|break|return|p?kill)\b"
)
FED_TO_ANOTHER_COMMAND = ("<(", ">(")


def command_without_endless_follows(command_string: str) -> str:
    shell_text = shell_text_outside_data_heredoc_bodies(command_string)
    corrected = command_string
    for words in _following_commands_in(shell_text):
        written_form = _pattern_up_to_the_last_follow_option(words)
        places = list(written_form.finditer(corrected))
        if len(places) != 1 or _something_ends_it(corrected, places[0]):
            continue
        start, end = places[0].span()
        read_once = WRITTEN_FOLLOW_OPTION_PATTERN.sub(
            _without_follow, corrected[start:end]
        )
        corrected = corrected[:start] + read_once + corrected[end:]
    return corrected


def _following_commands_in(shell_text: str):
    for written_words in simple_commands_in(shell_text):
        words = words_after_command_wrappers(written_words)
        if not words:
            continue
        program = words[0].rsplit("/", 1)[-1]
        if program == "tail" and _follows_a_file(words[1:]):
            yield words
        elif program == "ssh":
            yield from _following_commands_in(script_ssh_runs_remotely(words))
        elif program in SHELL_NAMES:
            yield from _following_commands_in(inline_program_after_option(words) or "")


def _follows_a_file(arguments: list[str]) -> bool:
    return (
        any(map(FOLLOW_OPTION_PATTERN.fullmatch, arguments))
        and not any(word.startswith(WAITS_FOR_A_PROCESS) for word in arguments)
        and FILE_NOTHING_IS_WRITTEN_TO not in arguments
    )


def _pattern_up_to_the_last_follow_option(words: list[str]) -> re.Pattern:
    last_option = max(
        index
        for index, word in enumerate(words)
        if index and FOLLOW_OPTION_PATTERN.fullmatch(word)
    )
    later_words = [
        rf"[\"']?{re.escape(word)}[\"']?" for word in words[1 : last_option + 1]
    ]
    written_form = r"[ \t]+".join([re.escape(words[0]), *later_words])
    return re.compile(written_form + r"(?=\s|$|[\"'|;&)])")


def _something_ends_it(command_string: str, place: re.Match) -> bool:
    text_before = command_string[: place.start()].rstrip()
    text_after = command_string[place.end() :]
    return text_before.endswith(FED_TO_ANOTHER_COMMAND) or bool(
        ENDING_COMMAND_PATTERN.search(text_after)
    )


def _without_follow(written_option: re.Match) -> str:
    option = written_option.group("option")
    if option.startswith("--") or len(option) == 2:
        return ""
    return written_option.group("space") + re.sub("[fF]", "", option, count=1)

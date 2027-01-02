from __future__ import annotations

import os
import re

from shell_data_heredoc_bodies import shell_text_outside_data_heredoc_bodies
from shell_simple_commands import simple_commands_in

HARMLESS_REDIRECTION_PATTERN = re.compile(r"(?:\d|&)?>>?\s*(?:/dev/null|&\d|&-)")
READ_ONLY_PROGRAMS = frozenset(
    "[ : basename cat cd cut date df diff dirname du echo false file grep head jq ls"
    " pgrep printf ps pwd readlink realpath rg sleep stat tail test tr true type uname"
    " uniq uptime wc which".split()
)
READ_ONLY_GIT_SUBCOMMANDS = frozenset(
    "blame cat-file check-ignore describe diff grep log ls-files ls-remote ls-tree"
    " merge-base rev-list rev-parse shortlog show status".split()
)
WRITING_OPTIONS_BY_PROGRAM = {
    "find": re.compile(r"-(delete|exec|execdir|ok|okdir|fprint\w*|fls)"),
    "sed": re.compile(r"-[a-zA-Z]*i.*|--in-place.*"),
}
GIT_OPTIONS_WITH_A_VALUE = frozenset({"-C", "-c", "--git-dir", "--work-tree"})


def changes_no_file(command_text: str) -> bool:
    shell_text = shell_text_outside_data_heredoc_bodies(command_text)
    if ">" in HARMLESS_REDIRECTION_PATTERN.sub("", shell_text):
        return False
    return all(map(_only_reads, simple_commands_in(shell_text)))


def only_git_changes_files(command_text: str) -> bool:
    shell_text = shell_text_outside_data_heredoc_bodies(command_text)
    if ">" in HARMLESS_REDIRECTION_PATTERN.sub("", shell_text):
        return False
    return all(
        os.path.basename(words[0]) == "git" or _only_reads(words)
        for words in simple_commands_in(shell_text)
        if words
    )


def _only_reads(simple_command: list[str]) -> bool:
    program = os.path.basename(simple_command[0])
    if program == "git":
        return _git_subcommand(simple_command) in READ_ONLY_GIT_SUBCOMMANDS
    writing_option = WRITING_OPTIONS_BY_PROGRAM.get(program)
    if writing_option is not None:
        return not any(map(writing_option.fullmatch, simple_command[1:]))
    return program in READ_ONLY_PROGRAMS


def _git_subcommand(simple_command: list[str]) -> str:
    words = iter(simple_command[1:])
    for word in words:
        if word in GIT_OPTIONS_WITH_A_VALUE:
            next(words, None)
        elif not word.startswith("-"):
            return word
    return ""

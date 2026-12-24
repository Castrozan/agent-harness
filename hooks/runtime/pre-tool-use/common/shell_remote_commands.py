from __future__ import annotations

SSH_OPTION_LETTERS_TAKING_A_VALUE = frozenset("BbcDEeFIiJLlmOoPpQRSWw")


def _operands_after_ssh_options(arguments):
    index = 0
    while index < len(arguments) and arguments[index].startswith("-"):
        value_is_a_separate_word = (
            len(arguments[index]) == 2
            and arguments[index][1] in SSH_OPTION_LETTERS_TAKING_A_VALUE
        )
        index += 2 if value_is_a_separate_word else 1
    return arguments[index:]


def script_ssh_runs_remotely(command_words):
    destination_and_command = _operands_after_ssh_options(command_words[1:])
    return " ".join(destination_and_command[1:])

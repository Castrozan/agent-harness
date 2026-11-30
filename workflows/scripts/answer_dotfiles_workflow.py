import argparse
import sys

from archon_answers import answer_run
from archon_runs import ANSWER_COMMAND_NAME


def answer_command(command_line_arguments: list[str]) -> str:
    parser = argparse.ArgumentParser(
        prog=ANSWER_COMMAND_NAME,
        description=(
            "Answer the gate an Archon workflow run is paused at with one of its "
            "declared options, resume the run and print its result."
        ),
    )
    parser.add_argument("run_identifier", help="the run ID the workflow printed")
    parser.add_argument("option", help="the option to choose at the gate")
    arguments = parser.parse_args(command_line_arguments)
    return answer_run(arguments.run_identifier, arguments.option)


def main() -> int:
    print(answer_command(sys.argv[1:]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

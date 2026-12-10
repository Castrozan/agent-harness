import argparse

PROGRAM = "knowledge-search"
DEFAULT_RESULTS = 5
DESCRIPTION = """\
Search this machine's knowledge files by keywords and meaning at once.

Write the searches yourself, one typed line per argument:
  lex:    words the text would contain; "quoted phrase" is exact, -word excludes
  vec:    the question in plain language
  hyde:   a sentence the answer itself would plausibly contain
  intent: what you are trying to achieve; optional and never searched alone

Give two or three lines worded differently. Results are ranked by fused keyword
and vector rank and are not reranked: judge relevance yourself and read the file
before relying on a snippet. An edited file is indexed again before the search.
"""
EXAMPLE = (
    f"example:\n  {PROGRAM} 'lex: rebuild sudoers' "
    "'vec: why does rebuild never ask for a password'"
)


def indexed_directories(settings):
    paths = sorted(
        collection["path"] for collection in settings["collections"].values()
    )
    return "indexed markdown, hidden directories excluded:\n" + "\n".join(
        f"  {path}" for path in paths
    )


def result_count(text):
    if not text.isdecimal() or int(text) < 1:
        raise argparse.ArgumentTypeError("give a whole number of results, at least 1")
    return int(text)


def parsed_arguments(settings, arguments):
    parser = argparse.ArgumentParser(
        prog=PROGRAM,
        description=DESCRIPTION,
        epilog=f"{indexed_directories(settings)}\n\n{EXAMPLE}",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("-n", "--results", type=result_count, default=DEFAULT_RESULTS)
    parser.add_argument("lines", nargs="+", metavar="LINE")
    return parser.parse_args(arguments)

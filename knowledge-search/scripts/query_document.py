SEARCH_TYPES = ("lex", "vec", "hyde")
INTENT_TYPE = "intent"
LINE_TYPES = (*SEARCH_TYPES, INTENT_TYPE)


class InvalidQuery(ValueError):
    pass


def single_line(text):
    line = " ".join(text.split())
    return line if line.count('"') % 2 == 0 else line.replace('"', "")


def typed_line(argument):
    line_type, separator, text = argument.partition(":")
    line_type = line_type.strip().lower()
    if not separator or line_type not in LINE_TYPES:
        raise InvalidQuery(
            f"'{single_line(argument)}' has no type: start every line with "
            "lex:, vec:, hyde: or intent:"
        )
    if not any(character.isalnum() for character in text):
        raise InvalidQuery(f"the {line_type}: line has no words")
    return line_type, single_line(text)


def query_document(arguments):
    lines = [typed_line(argument) for argument in arguments]
    intents = [text for line_type, text in lines if line_type == INTENT_TYPE]
    searches = [line for line in lines if line[0] != INTENT_TYPE]
    if not searches:
        raise InvalidQuery("give at least one lex:, vec: or hyde: line")
    if len(intents) > 1:
        raise InvalidQuery("give at most one intent: line")
    return "\n".join(
        [f"{INTENT_TYPE}: {text}" for text in intents]
        + [f"{line_type}: {text}" for line_type, text in searches]
    )

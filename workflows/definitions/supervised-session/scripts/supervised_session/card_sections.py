from supervised_session.board import pending_steering


def render_question(question: dict) -> list[str]:
    lines = [f"  {question['id']} ({question['task']}) {question['question']}"]
    if question["options"]:
        lines.append("     options: " + " | ".join(question["options"]))
    if question["recommendation"]:
        lines.append(
            f"     recommended: {question['recommendation']}. {question['why']}".rstrip()
        )
    return lines


def titled(title: str, lines: list[str]) -> list[str]:
    return [title, *lines] if lines else []


def needs_you_lines(unanswered: list[dict]) -> list[str]:
    return titled(
        "NEEDS YOU",
        [line for question in unanswered for line in render_question(question)],
    )


def decision_lines(board: dict) -> list[str]:
    return titled(
        "DECIDED FOR YOU",
        [
            f"  {decision['task']} {decision['decision']} ({decision['rule']})".rstrip()
            for decision in board["decisions"]
        ],
    )


def limit_lines(board: dict) -> list[str]:
    return titled(
        "AT A LIMIT, yours to do",
        [f"  {limit['what']} ({limit['rule']})" for limit in board["limits"]],
    )


def received_lines(board: dict, unread_inbox: list[dict]) -> list[str]:
    return titled(
        "RECEIVED, applies at the next lap",
        [
            f"  {entry.get('kind', 'steer')}: {entry['text'][:120]}"
            for entry in [*pending_steering(board), *unread_inbox]
        ],
    )

import json
import os

from interactive_session_detection import CLAWDE_BACKGROUND_AGENT_ENVIRONMENT_MARKER

AGENTS_DENIED_DESTRUCTIVE_COMMANDS_FILE = os.path.join(
    os.path.expanduser("~"), "clawde", "agents-denied-destructive-commands.json"
)


def _agents_denied_destructive_commands() -> list:
    try:
        with open(
            AGENTS_DENIED_DESTRUCTIVE_COMMANDS_FILE, encoding="utf-8"
        ) as declaration_file:
            declared_agents = json.load(declaration_file)
    except (OSError, ValueError):
        return []
    return declared_agents if isinstance(declared_agents, list) else []


def session_may_destroy() -> bool:
    running_agent_name = os.environ.get(CLAWDE_BACKGROUND_AGENT_ENVIRONMENT_MARKER, "")
    return (
        not running_agent_name
        or running_agent_name not in _agents_denied_destructive_commands()
    )

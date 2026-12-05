import json
import subprocess

from .port import AgentPane, PaneAgentState, TerminalMultiplexer

PROMPT_DELIVERY_OBSERVATION_TIMEOUT_MILLISECONDS = 2000
HERDR_COMMAND_TIMEOUT_SECONDS = 10.0
HARNESSES_REPORTING_SESSION_IDENTIFIERS = frozenset({"claude", "codex", "opencode"})


def run_herdr_command(arguments: list[str]) -> subprocess.CompletedProcess:
    full_arguments = ["herdr", *arguments]
    try:
        return subprocess.run(
            full_arguments,
            capture_output=True,
            text=True,
            check=False,
            timeout=HERDR_COMMAND_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired) as failure:
        return subprocess.CompletedProcess(full_arguments, 1, "", str(failure))


def read_herdr_result(arguments: list[str]) -> dict:
    result = run_herdr_command(arguments)
    if result.returncode != 0:
        return {}
    try:
        return json.loads(result.stdout)["result"]
    except (json.JSONDecodeError, KeyError, TypeError):
        return {}


def run_herdr_command_or_raise(arguments: list[str]) -> subprocess.CompletedProcess:
    result = run_herdr_command(arguments)
    if result.returncode != 0:
        raise RuntimeError(result.stderr or result.stdout or "herdr command failed")
    return result


def harness_session_identifier(agent_session: object) -> str | None:
    if not isinstance(agent_session, dict) or agent_session.get("kind") != "id":
        return None
    if agent_session.get("agent") not in HARNESSES_REPORTING_SESSION_IDENTIFIERS:
        return None
    session_identifier = agent_session.get("value")
    return session_identifier if isinstance(session_identifier, str) else None


class HerdrMultiplexer(TerminalMultiplexer):
    transport_name = "herdr"

    def discover_agent_panes(self) -> list[AgentPane]:
        panes = read_herdr_result(["pane", "list"]).get("panes", [])
        agent_panes = [
            pane for pane in panes if pane.get("agent") and pane.get("pane_id")
        ]
        if not agent_panes:
            return []
        tab_labels_by_tab_id = self._tab_labels_by_tab_id()
        return [
            AgentPane(
                multiplexer=self,
                pane_id=pane["pane_id"],
                peer_label=tab_labels_by_tab_id.get(pane.get("tab_id") or ""),
                harness=pane["agent"],
                agent_status=pane.get("agent_status"),
                working_directory=pane.get("cwd"),
                session_identifier=harness_session_identifier(
                    pane.get("agent_session")
                ),
            )
            for pane in agent_panes
        ]

    def read_agent_state(self, pane_id: str) -> PaneAgentState | None:
        pane = read_herdr_result(["pane", "get", pane_id]).get("pane")
        if not pane:
            return None
        return PaneAgentState(
            harness=pane.get("agent"), agent_status=pane.get("agent_status")
        )

    def capture_recent_text(self, pane_id: str, line_count: int) -> str:
        result = run_herdr_command(
            [
                "pane",
                "read",
                pane_id,
                "--source",
                "recent-unwrapped",
                "--lines",
                str(line_count),
            ]
        )
        return result.stdout if result.returncode == 0 else ""

    def capture_visible_styled_screen(self, pane_id: str) -> str:
        return run_herdr_command_or_raise(
            ["pane", "read", pane_id, "--source", "visible", "--format", "ansi"]
        ).stdout

    def submit_prompt(self, pane_id: str, content: str) -> None:
        run_herdr_command_or_raise(
            [
                "agent",
                "prompt",
                pane_id,
                content,
                "--wait",
                "--until",
                "working",
                "--until",
                "blocked",
                "--timeout",
                str(PROMPT_DELIVERY_OBSERVATION_TIMEOUT_MILLISECONDS),
            ]
        )

    def send_interrupt(self, pane_id: str) -> None:
        run_herdr_command(["pane", "send-keys", pane_id, "C-c"])

    @staticmethod
    def _tab_labels_by_tab_id() -> dict[str, str]:
        tabs = read_herdr_result(["tab", "list"]).get("tabs", [])
        return {
            tab["tab_id"]: tab["label"]
            for tab in tabs
            if tab.get("tab_id") and tab.get("label")
        }

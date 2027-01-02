import dataclasses
import re

from ... import claude_session

HARNESS_BY_REX_APPLICATION = {
    "claude-code": "claude",
    "codex": "codex",
    "opencode": "opencode",
}
AGENT_STATUS_BY_REX_PROGRAM_STATE = {
    "idle": "idle",
    "working": "working",
    "done": "done",
    "blocked": "blocked",
}
RESUME_COMMAND_SESSION_ARGUMENTS = ("--resume", "resume", "--session")
UNNAMED_WINDOW_LABEL_PATTERN = re.compile(r"Window [0-9a-f]{8}")


def root_program_record(program_status: dict | None) -> dict | None:
    records = (program_status or {}).get("records") or []
    return next((record for record in records if not record.get("id")), None)


def session_identifier_from_resume_command(command: list[str]) -> str | None:
    for position, argument in enumerate(command[1:-1], start=1):
        if argument in RESUME_COMMAND_SESSION_ARGUMENTS:
            return command[position + 1]
    return None


def resume_record_session_identifier(record: dict) -> str | None:
    return session_identifier_from_resume_command(record.get("command") or [])


@dataclasses.dataclass
class RexTerminalBlock:
    session_id: str
    block_id: str
    window_label: str | None
    program_record: dict | None = None
    foreground_process: dict | None = None
    resume_records: list[dict] = dataclasses.field(default_factory=list)

    def program_owner_process_identifier(self) -> int | None:
        return ((self.program_record or {}).get("owner") or {}).get("pid")

    def harness(self) -> str | None:
        owner_process_identifier = self.program_owner_process_identifier()
        if owner_process_identifier is None:
            return None
        if (self.foreground_process or {}).get("pid") != owner_process_identifier:
            return None
        return HARNESS_BY_REX_APPLICATION.get(
            self.program_record.get("effective_app") or self.program_record.get("app")
        )

    def agent_status(self) -> str | None:
        if self.program_record is None:
            return None
        status = AGENT_STATUS_BY_REX_PROGRAM_STATE.get(
            self.program_record.get("state"), "idle"
        )
        if status == "working" and claude_session.turn_is_over(
            self.claude_session_record()
        ):
            return "done"
        return status

    def claude_session_record(self) -> dict:
        if self.harness() != "claude":
            return {}
        return claude_session.read_claude_session_record(
            self.program_owner_process_identifier(), self.working_directory()
        )

    def turn_ended_at_epoch_seconds(self) -> float | None:
        return claude_session.turn_ended_at_epoch_seconds(self.claude_session_record())

    def program_state(self) -> str | None:
        return (self.program_record or {}).get("state")

    def working_directory(self) -> str | None:
        return (self.foreground_process or {}).get("cwd")

    def owned_resume_records(self) -> list[dict]:
        owner_process_identifier = self.program_owner_process_identifier()
        return [
            record
            for record in self.resume_records
            if (record.get("owner") or {}).get("pid") == owner_process_identifier
        ]

    def session_identifier(self) -> str | None:
        owned_records = self.owned_resume_records()
        chosen_records = [record for record in owned_records if record.get("chosen")]
        session_identifiers = map(
            resume_record_session_identifier, chosen_records or owned_records
        )
        return self.claude_session_identifier() or next(
            filter(None, session_identifiers), None
        )

    def claude_session_identifier(self) -> str | None:
        if self.harness() != "claude":
            return None
        return self.claude_session_record().get("sessionId")

    def peer_label(self) -> str | None:
        if not self.window_label:
            return None
        if UNNAMED_WINDOW_LABEL_PATTERN.fullmatch(self.window_label):
            return None
        return self.window_label

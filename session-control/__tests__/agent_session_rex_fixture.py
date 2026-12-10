import json
import os

from agent_session_command_runner import SESSION_IDENTIFIER

REX_BLOCK_IDENTIFIER = "block:enclosing"
REX_REPLACEMENT_BLOCK_IDENTIFIER = "block:replacement"
REX_WORKING_DIRECTORY = "/work/tree"
UNRELATED_PROCESS_IDENTIFIER = 2**31 - 1
REX_WINDOW_IDENTIFIER = "window:enclosing"
REX_OTHER_WINDOW_IDENTIFIER = "window:other"
REX_NEIGHBOUR_BLOCK_IDENTIFIER = "block:neighbour"


def rex_resume_record(program="claude", command=None, trusted=True):
    return {
        "owner": {"pid": os.getpid(), "name": program},
        "program": program,
        "cwd": REX_WORKING_DIRECTORY,
        "chosen": True,
        "trusted": trusted,
        "command": command or ["claude", "--resume", SESSION_IDENTIFIER],
    }


def rex_codex_resume_record():
    return rex_resume_record("codex", ["codex", "resume", SESSION_IDENTIFIER])


def rex_opencode_resume_record():
    return rex_resume_record("opencode", ["opencode", "--session", SESSION_IDENTIFIER])


def rex_program_status_event(block_identifier, state, record_identifier=""):
    return {
        "type": "session_event",
        "payload": {
            "event": {
                "type": "block_event",
                "payload": {
                    "block_id": block_identifier,
                    "name": "program_status_changed",
                    "payload": {
                        "id": record_identifier,
                        "record": {"state": state},
                    },
                },
            }
        },
    }


def rex_session_view(
    focused_block_identifier=REX_NEIGHBOUR_BLOCK_IDENTIFIER,
    zoomed_block_identifier=None,
    active_window_identifier=REX_WINDOW_IDENTIFIER,
):
    window = {
        "window_id": REX_WINDOW_IDENTIFIER,
        "focused_block_id": focused_block_identifier,
    }
    if zoomed_block_identifier:
        window["zoomed_block_id"] = zoomed_block_identifier
    return {"active_window_id": active_window_identifier, "windows": [window]}


def rex_environment(
    block_child_process_identifier=None,
    resume_records=None,
    events=None,
    session_view=None,
):
    if block_child_process_identifier is None:
        block_child_process_identifier = os.getpid()
    if resume_records is None:
        resume_records = [rex_resume_record()]
    if events is None:
        events = [rex_program_status_event(REX_BLOCK_IDENTIFIER, "done")]
    return {
        "HERDR_PANE_ID": "",
        "REX_BLOCK": REX_BLOCK_IDENTIFIER,
        "REX_PROCESS_RESPONSE": json.dumps(
            {"child": {"pid": block_child_process_identifier, "name": "claude"}}
        ),
        "REX_PROGRAM_STATUS_RESPONSE": json.dumps(
            {"records": [{"state": "working", "app": "claude-code"}]}
        ),
        "REX_RESUME_RECORDS_RESPONSE": json.dumps({"records": resume_records}),
        "REX_EVENTS": "\n".join(json.dumps(event) for event in events),
        "REX_SESSION_VIEW_RESPONSE": json.dumps(session_view or rex_session_view()),
    }

import json
import subprocess
import time
from pathlib import Path

WAIT_COMMAND_NAME = "dotfiles-workflow-wait"
ANSWER_COMMAND_NAME = "dotfiles-workflow-answer"
PAUSED_STATUS = "paused"
RESUME_POLL_SECONDS = 1
RESUME_POLL_ATTEMPTS = 30
MAXIMUM_WAIT_SECONDS = 540
ARCHON_REQUEST_TIMEOUT_SECONDS = 120
WAIT_GRACE_SECONDS = 60
TERMINAL_STATUSES = frozenset({"completed", "failed", "cancelled"})


def parsed_reply(completed: subprocess.CompletedProcess) -> dict:
    try:
        reply = json.loads(completed.stdout)
    except json.JSONDecodeError:
        raise SystemExit(
            completed.stderr.strip()
            or completed.stdout.strip()
            or "archon returned no output"
        ) from None
    if not reply.get("ok", True):
        raise SystemExit(reply.get("error", "archon refused the request"))
    return reply


def run_archon_json(
    archon_arguments: list[str], working_directory: Path | None = None
) -> dict:
    try:
        completed = subprocess.run(
            archon_arguments,
            cwd=working_directory,
            capture_output=True,
            text=True,
            check=False,
            timeout=ARCHON_REQUEST_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        raise SystemExit(
            f"archon gave no answer within {ARCHON_REQUEST_TIMEOUT_SECONDS} seconds"
        ) from None
    return parsed_reply(completed)


def wait_for_run(run_identifier: str) -> None:
    try:
        subprocess.run(
            [
                "archon",
                "workflow",
                "wait",
                run_identifier,
                "--json",
                "--timeout",
                str(MAXIMUM_WAIT_SECONDS),
            ],
            capture_output=True,
            text=True,
            check=False,
            timeout=MAXIMUM_WAIT_SECONDS + WAIT_GRACE_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return


def failed_node_errors(terminal_record: dict) -> list[str]:
    return [
        node["error"]
        for node in terminal_record.get("nodes") or []
        if isinstance(node, dict)
        and node.get("state") == "failed"
        and node.get("error")
    ]


def rendered_returns(terminal_record: dict) -> str:
    returned_value = (terminal_record.get("returns") or {}).get("value")
    if returned_value is None:
        return "\n".join(
            [
                terminal_record.get("error") or "the workflow returned no result",
                *failed_node_errors(terminal_record),
            ]
        )
    return (
        returned_value
        if isinstance(returned_value, str)
        else json.dumps(returned_value, indent=2)
    )


def rendered_outcome(run_identifier: str, run_record: dict) -> str:
    status = run_record.get("status", "unknown")
    if status not in TERMINAL_STATUSES:
        return (
            f"status={status}: still running; run {WAIT_COMMAND_NAME} "
            f"{run_identifier} again"
        )
    return (
        f"status={status}\n{rendered_returns(run_record.get('terminal_record') or {})}"
    )


def rendered_option(option: dict) -> str:
    return f"  {option.get('id')}: {option.get('label')}. {option.get('does')}"


def rendered_recommendation(recommendation: dict) -> list[str]:
    if not recommendation:
        return []
    return [
        f"Recommended: {recommendation.get('option')} "
        f"({recommendation.get('confidence')} confidence): {recommendation.get('why')}"
    ]


def rendered_gate(run_identifier: str, gate: dict | None) -> str:
    if gate is None or not gate.get("options"):
        return (
            f"status={PAUSED_STATUS}: waiting at a gate; read it with archon "
            f"workflow attention {run_identifier}"
        )
    return "\n".join(
        [
            f"status={PAUSED_STATUS}: {gate.get('node')} waits for an answer",
            str(gate.get("message")),
            *map(rendered_option, gate["options"]),
            *rendered_recommendation(gate.get("recommendation") or {}),
            f"Answer with: {ANSWER_COMMAND_NAME} {run_identifier} <option>",
        ]
    )


def run_record_of(run_identifier: str) -> dict:
    return run_archon_json(["archon", "workflow", "get", run_identifier, "--json"])


def open_gate(run_identifier: str) -> dict | None:
    gate = run_archon_json(
        ["archon", "workflow", "attention", run_identifier, "--json"]
    ).get("item")
    return gate if isinstance(gate, dict) and gate.get("kind") == "attention" else None


def report_run(run_identifier: str) -> str:
    wait_for_run(run_identifier)
    run_record = run_record_of(run_identifier)
    if run_record.get("status") == PAUSED_STATUS:
        return rendered_gate(run_identifier, open_gate(run_identifier))
    return rendered_outcome(run_identifier, run_record)


def waits_at(run_identifier: str, occurrence: str) -> bool:
    if run_record_of(run_identifier).get("status") != PAUSED_STATUS:
        return False
    gate = open_gate(run_identifier)
    return gate is not None and gate.get("occurrence") == occurrence


def wait_until_resumed(run_identifier: str, occurrence: str) -> None:
    for _ in range(RESUME_POLL_ATTEMPTS):
        if not waits_at(run_identifier, occurrence):
            return
        time.sleep(RESUME_POLL_SECONDS)
    raise SystemExit(
        f"the answer was recorded but run {run_identifier} did not resume within "
        f"{RESUME_POLL_ATTEMPTS * RESUME_POLL_SECONDS} seconds; run "
        f"{WAIT_COMMAND_NAME} {run_identifier}"
    )


def answer_run(run_identifier: str, choice: str) -> str:
    gate = open_gate(run_identifier)
    if gate is None:
        raise SystemExit(f"run {run_identifier} is not waiting for an answer")
    legal = [option.get("id") for option in gate.get("options") or []]
    if choice not in legal:
        raise SystemExit(
            f"{choice} is not an option at {gate.get('node')}: choose one of "
            + ", ".join(legal)
        )
    run_archon_json(
        [
            "archon",
            "workflow",
            "respond",
            run_identifier,
            choice,
            "--occurrence",
            gate["occurrence"],
            "--detach",
            "--json",
        ]
    )
    wait_until_resumed(run_identifier, gate["occurrence"])
    return report_run(run_identifier)

import time

from archon_runs import (
    PAUSED_STATUS,
    WAIT_COMMAND_NAME,
    open_gate,
    report_run,
    run_archon_json,
    run_record_of,
)

RESUME_POLL_SECONDS = 1
RESUME_POLL_ATTEMPTS = 30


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

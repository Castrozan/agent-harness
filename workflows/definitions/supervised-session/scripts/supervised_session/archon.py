import json
import os
import socket
import subprocess
import tempfile
from pathlib import Path

from archon_runs import TERMINAL_STATUSES, run_archon_json
from dotfiles_workflow import PROVIDER_CONFIGURATIONS_VARIABLE, resolve_provider
from supervised_session import roles
from workspaces import is_inside_git_checkout, workspace_arguments

WORKFLOW_NAME = "supervised-session"
COMMAND_TIMEOUT_SECONDS = 90


def provider_configurations() -> dict[str, str]:
    return json.loads(os.environ.get(PROVIDER_CONFIGURATIONS_VARIABLE, "{}"))


def resolve_run_provider(requested_provider: str) -> str:
    return resolve_provider(
        requested_provider or None, dict(os.environ), provider_configurations()
    )


def run_archon_text(root: Path, *arguments: str) -> None:
    completed = subprocess.run(
        ["archon", *arguments],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=COMMAND_TIMEOUT_SECONDS,
        check=False,
    )
    if completed.returncode != 0:
        raise SystemExit((completed.stderr or completed.stdout)[-600:])


def model_arguments(model_bindings: list[str]) -> list[str]:
    return [argument for binding in model_bindings for argument in ("--model", binding)]


def launch(
    root: Path,
    goal: str,
    state_directory: Path,
    provider: str,
    model_bindings: list[str],
) -> str:
    reply = run_archon_json(
        [
            "archon",
            "workflow",
            "run",
            WORKFLOW_NAME,
            *workspace_arguments(root, is_inside_git_checkout(root)),
            "--config",
            provider_configurations()[provider],
            *model_arguments(model_bindings),
            "--detach",
            "--json",
            "--input",
            f"state={state_directory}",
            goal,
        ],
        root,
    )
    return reply["runId"]


def resolve_roles(root: Path, provider: str, model_bindings: list[str]) -> list[dict]:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json") as stubs_file:
        stubs_file.write(json.dumps(roles.ROLE_REACHING_STUBS))
        stubs_file.flush()
        reply = run_archon_json(
            [
                "archon",
                "workflow",
                "run",
                WORKFLOW_NAME,
                *workspace_arguments(root, is_inside_git_checkout(root)),
                "--dry-run",
                "--stubs",
                stubs_file.name,
                "--default-stubs",
                "--json",
                "--config",
                provider_configurations()[provider],
                *model_arguments(model_bindings),
                "--input",
                "state=unused",
                "resolve roles",
            ],
            root,
        )
    return roles.roles_from_trace(reply["trace"])


def terminal_error(detail: dict) -> str:
    return (detail.get("terminal_record") or {}).get("error") or ""


def execution_owner(detail: dict) -> dict:
    return (detail.get("metadata") or {}).get("execution_owner") or {}


def run_status(root: Path, run_id: str) -> dict:
    detail = run_archon_json(["archon", "workflow", "get", run_id, "--json"], root)
    return {
        "status": detail["status"],
        "error": terminal_error(detail),
        "transcript": detail.get("transcript_path") or "",
        "owner": execution_owner(detail),
    }


def gate_occurrence(root: Path, run_id: str) -> str:
    reply = run_archon_json(["archon", "workflow", "attention", run_id, "--json"], root)
    return (reply.get("item") or {}).get("occurrence", "")


def release_gate(root: Path, run_id: str, text: str) -> None:
    occurrence = gate_occurrence(root, run_id)
    if not occurrence:
        raise SystemExit(f"run {run_id} is paused without an attention item")
    run_archon_json(
        [
            "archon",
            "workflow",
            "answer",
            run_id,
            "--occurrence",
            occurrence,
            "--text",
            text,
            "--json",
        ],
        root,
    )
    run_archon_text(root, "workflow", "resume", run_id, "--detach")


def stop_run(root: Path, run_id: str) -> None:
    for verb in ("cancel", "abandon"):
        subprocess.run(
            ["archon", "workflow", verb, run_id],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=COMMAND_TIMEOUT_SECONDS,
            check=False,
        )
        if run_status(root, run_id)["status"] in TERMINAL_STATUSES:
            return
    raise SystemExit(f"run {run_id} did not stop")


def wait_for_attention(root: Path, run_id: str, timeout: float) -> None:
    try:
        subprocess.run(
            ["archon", "workflow", "wait", run_id, "--json"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return


def owner_is_alive(owner: dict) -> bool | None:
    process_identifier = owner.get("pid")
    if not process_identifier or owner.get("host") != socket.gethostname():
        return None
    try:
        os.kill(int(process_identifier), 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True

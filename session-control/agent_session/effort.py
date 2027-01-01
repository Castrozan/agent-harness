from __future__ import annotations

import json
import os
import secrets
import subprocess
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .harness import command_words
from .processes import process_info_for

MAXIMUM_ANCESTOR_HOPS = 12
OPENCODE_API_TIMEOUT_SECONDS = 30
OPENCODE_DEFAULT_VARIANT = "default"
OPENCODE_EFFORT_REQUESTS = ".local/state/agent-session/opencode-effort"
OPENCODE_WINDOW_TIMEOUT_SECONDS = 5
RESTARTED_HARNESS_LEVELS = {
    "claude": ("low", "medium", "high", "xhigh", "max"),
    "codex": ("low", "medium", "high", "xhigh", "max"),
    "pi": ("off", "minimal", "low", "medium", "high", "xhigh", "max"),
}
HARNESS_NAMES = frozenset({*RESTARTED_HARNESS_LEVELS, "opencode"})


class EffortUnavailable(Exception):
    pass


def enclosing_harness() -> tuple[str, int]:
    process_identifier = os.getpid()
    for _ in range(MAXIMUM_ANCESTOR_HOPS):
        process_information = process_info_for(process_identifier)
        if process_information is None:
            break
        parent_identifier, command_line = process_information
        for word in command_words(command_line)[:2]:
            if Path(word).name in HARNESS_NAMES:
                return Path(word).name, process_identifier
        process_identifier = parent_identifier
    raise EffortUnavailable(
        "This command does not run inside a Claude Code, Codex, OpenCode or Pi session."
    )


def _environment_value(name: str) -> str:
    value = os.environ.get(name, "")
    if not value:
        raise EffortUnavailable(f"This session does not report its effort: {name} is unset.")
    return value


def _codex_turn_context() -> dict:
    session_identifier = _environment_value("CODEX_THREAD_ID")
    sessions = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "sessions"
    turn_context = {}
    for rollout_path in sessions.rglob(f"rollout-*-{session_identifier}.jsonl"):
        with rollout_path.open(encoding="utf-8") as rollout_file:
            for line in rollout_file:
                if '"turn_context"' not in line:
                    continue
                record = json.loads(line)
                if record.get("type") == "turn_context":
                    turn_context = record["payload"]
    if not turn_context.get("effort") or not turn_context.get("model"):
        raise EffortUnavailable("Codex has recorded no model and effort for this session.")
    return turn_context


@contextmanager
def _opencode_server() -> Iterator[tuple[str, dict[str, str]]]:
    environment = {**os.environ, "OPENCODE_SERVER_PASSWORD": secrets.token_hex(32)}
    with subprocess.Popen(
        ["opencode", "serve", "--port", "0"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        text=True,
        env=environment,
    ) as server:
        try:
            for line in server.stdout:
                _, listening, address = line.partition("listening on ")
                if listening:
                    yield address.strip(), environment
                    return
            raise EffortUnavailable("OpenCode's server ended before it listened.")
        finally:
            server.terminate()


def _opencode_request(
    method: str,
    path: str,
    body: dict | None = None,
    server: tuple[str, dict[str, str]] | None = None,
) -> dict:
    command = ["opencode", "api", method, path]
    environment = None
    if server is not None:
        address, environment = server
        command += ["--server", address]
    if body is not None:
        command += ["--data", json.dumps(body)]
    completed = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=False,
        timeout=OPENCODE_API_TIMEOUT_SECONDS,
        env=environment,
    )
    if completed.returncode != 0:
        raise EffortUnavailable(
            completed.stderr.strip() or f"opencode api {method} {path} failed"
        )
    if not completed.stdout.strip():
        return {}
    try:
        response = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise EffortUnavailable(f"OpenCode answered: {completed.stdout.strip()}") from error
    if "data" not in response:
        raise EffortUnavailable(f"OpenCode answered: {completed.stdout.strip()}")
    return response


def _opencode_session_path() -> str:
    return f"/api/session/{_environment_value('OPENCODE_SESSION_ID')}"


def _opencode_model() -> dict:
    model = _opencode_request("get", _opencode_session_path())["data"].get("model")
    if not model:
        raise EffortUnavailable("OpenCode has recorded no model for this session.")
    return model


def _opencode_effort() -> str:
    return _opencode_model().get("variant") or OPENCODE_DEFAULT_VARIANT


def _opencode_models() -> list[dict]:
    deadline = time.monotonic() + OPENCODE_API_TIMEOUT_SECONDS
    with _opencode_server() as server:
        while time.monotonic() < deadline:
            models = _opencode_request("get", "/api/model", server=server)["data"]
            if models:
                return models
    raise EffortUnavailable("OpenCode listed no models.")


def _opencode_levels(model: dict) -> list[str]:
    for candidate in _opencode_models():
        if (candidate["id"], candidate["providerID"]) == (model["id"], model["providerID"]):
            return [variant["id"] for variant in candidate.get("variants") or []]
    raise EffortUnavailable(f"OpenCode does not list the model {model['id']}.")


def _switch_opencode_window(level: str) -> None:
    request = (
        Path.home() / OPENCODE_EFFORT_REQUESTS / _environment_value("OPENCODE_SESSION_ID")
    )
    request.parent.mkdir(parents=True, exist_ok=True)
    draft = request.with_suffix(".draft")
    draft.write_text(level, encoding="utf-8")
    draft.replace(request)
    deadline = time.monotonic() + OPENCODE_WINDOW_TIMEOUT_SECONDS
    while request.exists():
        if time.monotonic() > deadline:
            request.unlink(missing_ok=True)
            raise EffortUnavailable(
                "No open OpenCode window showing this session took the change. "
                "A window opened before this feature needs reopening."
            )
        time.sleep(0.1)


def switch_opencode_effort(level: str) -> str:
    model = _opencode_model()
    require_level(level, _opencode_levels(model), model["id"])
    _switch_opencode_window(level)
    _opencode_request(
        "post", f"{_opencode_session_path()}/model", {"model": {**model, "variant": level}}
    )
    effort = _opencode_effort()
    if effort != level:
        raise EffortUnavailable(f"OpenCode kept effort {effort} instead of {level}.")
    return effort


def current_effort(harness_name: str) -> str:
    if harness_name == "claude":
        return _environment_value("CLAUDE_EFFORT")
    if harness_name == "codex":
        return _codex_turn_context()["effort"]
    if harness_name == "pi":
        return _environment_value("PI_REASONING_LEVEL")
    return _opencode_effort()


def require_level(level: str, levels, owner: str) -> None:
    if level not in levels:
        raise EffortUnavailable(
            f"{owner} has no effort {level}; choose from: {', '.join(levels) or 'none'}."
        )


def _without_option(words: list[str], option: str) -> list[str]:
    kept = []
    skip_value = False
    for word in words:
        if skip_value:
            skip_value = False
        elif word == option:
            skip_value = True
        elif not word.startswith(f"{option}="):
            kept.append(word)
    return kept


def command_at_effort(program: str, words: list[str], level: str) -> list[str]:
    if program == "claude":
        return [*_without_option(words, "--effort"), "--effort", level]
    if program == "codex":
        return [*words, "-c", f"model_reasoning_effort={level}"]
    if program == "pi":
        return [*_without_option(words, "--thinking"), "--thinking", level]
    raise EffortUnavailable(f"{program} cannot change its effort.")


def continuation_prompt(level: str) -> str:
    return (
        f"This session was restarted to run at effort {level}. Run `agent-session effort`, "
        "tell the user the level it prints, then continue from where you left off."
    )

import contextlib
import hashlib
import io
import json
import os
import sys
import tempfile

from unrun_changed_code import report_unrun_changed_code

DISPATCHER_MODULE = "pre-tool-use-dispatcher"
MODULE_DIRECTORIES = (
    "hooks/runtime",
    "hooks/integrations/opencode/policy-transport",
    "servants",
)
FINAL_ANSWER = "dispatcher"
VERDICTS_BY_STRENGTH = ("advise", "allow", "ask", "block", "deny")


def strongest_verdict(results: dict) -> str | None:
    verdicts = [result["verdict"] for result in results.values()]
    return max(
        (verdict for verdict in verdicts if verdict in VERDICTS_BY_STRENGTH),
        key=VERDICTS_BY_STRENGTH.index,
        default=None,
    )


def add_module_directories(program_directory: str) -> None:
    for module_directory in MODULE_DIRECTORIES:
        root = os.path.join(program_directory, module_directory)
        for directory, child_directories, _ in os.walk(root):
            child_directories[:] = [
                child for child in child_directories if child != "__pycache__"
            ]
            sys.path.insert(0, directory)


def described_result(result) -> dict | None:
    if result is None:
        return None
    description = {
        "verdict": result.decision or "advise",
        "text": result.reason or result.additional_context or result.system_message,
    }
    if result.updated_input is not None:
        description["rewrite"] = json.dumps(result.updated_input, sort_keys=True)
    return description if any(description.values()) else None


def recorded(handler, results: dict):
    original_handle = handler.imported_handle()

    def settle(produce, *arguments):
        try:
            produced = produce(*arguments)
        except Exception as error:
            results[handler.handler_module_name] = {
                "verdict": "crash",
                "text": f"{type(error).__name__}: {error}",
            }
            raise
        if callable(produced):
            return lambda: settle(produced)
        description = described_result(produced)
        if description:
            results[handler.handler_module_name] = description
        return produced

    return lambda hook_input: settle(original_handle, hook_input)


def judge(dispatcher, dispatch, hook_input: dict, surface: str) -> dict:
    results: dict = {}
    handlers = [
        dispatch.HookHandler(
            handler_module_name=handler.handler_module_name,
            handle=recorded(handler, results),
            tool_matcher=handler.tool_matcher,
            surfaces=handler.surfaces,
        )
        for handler in dispatcher.PRE_TOOL_USE_HANDLERS
    ]
    answer = io.StringIO()
    with contextlib.redirect_stdout(answer), contextlib.redirect_stderr(io.StringIO()):
        outcome = dispatch.run_handlers(hook_input, handlers, surface)
        dispatcher.emit_pretooluse_decision(outcome)
    final_verdict = (
        (outcome.decision or "advise") if answer.getvalue().strip() else None
    )
    if final_verdict != strongest_verdict(results):
        results[FINAL_ANSWER] = {"verdict": str(final_verdict), "text": ""}
    return results


def tool_input_as_sent(call: dict):
    recorded_input = call["tool_input"]
    if call["harness"] == "codex" and isinstance(recorded_input, str):
        return {"command": recorded_input}
    return recorded_input


def payload_of(line: str) -> dict:
    call = json.loads(line)
    identity = hashlib.blake2b(line.encode(), digest_size=8).hexdigest()
    return {
        "hook_event_name": "PreToolUse",
        "session_id": f"replay-{identity}",
        "tool_use_id": f"replay-{identity}",
        "tool_name": call["tool_name"],
        "tool_input": tool_input_as_sent(call),
        "cwd": call["cwd"],
    }


def answer_to(dispatcher, dispatch, line: str) -> dict:
    sys.stdin = io.StringIO(json.dumps(payload_of(line)))
    try:
        hook_input = dispatch.dispatched_hook_input_or_exit(("PreToolUse",))
    except SystemExit:
        return {FINAL_ANSWER: {"verdict": "unread", "text": ""}}
    return judge(dispatcher, dispatch, hook_input, json.loads(line)["harness"])


def main() -> None:
    os.environ["XDG_STATE_HOME"] = tempfile.mkdtemp()
    sys.dont_write_bytecode = True
    report_unrun_changed_code(sys.argv[1])
    add_module_directories(sys.argv[1])
    import hook_dispatch

    dispatcher = __import__(DISPATCHER_MODULE)
    for line in sys.stdin:
        print(json.dumps(answer_to(dispatcher, hook_dispatch, line)))


if __name__ == "__main__":
    main()

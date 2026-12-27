import importlib
import os
import signal
import sys

from hook_dispatch import HandlerResult
from interactive_session_detection import is_keyboard_driven_interactive_session


PUBLIC_HOOK_TIMEOUT_SECONDS_BY_EVENT = {"SessionStart": 5, "Stop": 8}


def raise_hook_timeout(signal_number, frame):
    raise TimeoutError("Wellput took too long")


def load_public_hook():
    hook_path = os.environ["DOTFILES_WELLPUT_HOOK"]
    sys.path.insert(0, os.path.dirname(hook_path))
    return importlib.import_module(os.path.splitext(os.path.basename(hook_path))[0])


def run_public_hook(hook_input):
    signal.signal(signal.SIGALRM, raise_hook_timeout)
    signal.alarm(PUBLIC_HOOK_TIMEOUT_SECONDS_BY_EVENT[hook_input["hook_event_name"]])
    try:
        output = load_public_hook().hook_output(hook_input)
    finally:
        signal.alarm(0)
    if not isinstance(output, dict):
        raise ValueError("Wellput hook output must be an object")
    return output


def startup_context_result(output):
    context = output.get("hookSpecificOutput", {}).get("additionalContext", "")
    if not isinstance(context, str):
        raise ValueError("Wellput startup context must be text")
    return HandlerResult(additional_context=context) if context else None


def public_hook_result(output):
    if output.get("decision") == "block" or output.get("continue") is False:
        return HandlerResult(
            decision="block",
            reason=output.get("reason") or output.get("stopReason"),
        )
    return startup_context_result(output)


def handle(hook_input):
    event = hook_input.get("hook_event_name")
    if event not in ("SessionStart", "Stop"):
        return None
    if not is_keyboard_driven_interactive_session():
        return None
    try:
        return public_hook_result(run_public_hook(hook_input))
    except (Exception, SystemExit) as error:
        return HandlerResult(
            decision="block",
            reason=f"Wellput could not run: {type(error).__name__}: {error}",
        )

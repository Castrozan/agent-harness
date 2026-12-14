import ast
import subprocess
import sys
from pathlib import Path

from hook_module_loader import HOOK_SUBPROCESS_TIMEOUT_SECONDS

HOOKS_ROOT = Path(__file__).resolve().parents[3]
HOOK_DISPATCH_SOURCE = HOOKS_ROOT / "common" / "hook_dispatch.py"

DISPATCHER_SOURCES = [
    next(HOOKS_ROOT.rglob(dispatcher_name))
    for dispatcher_name in (
        "pre-tool-use-dispatcher.py",
        "post-tool-use-dispatcher.py",
        "stop-dispatcher.py",
        "session-start-dispatcher.py",
    )
]

MODULES_TOO_EXPENSIVE_FOR_EVERY_TOOL_CALL = {"dataclasses", "typing", "inspect"}
MODULES_TOO_EXPENSIVE_FOR_A_SYS_PATH_BOOTSTRAP = {"pathlib"}


def module_level_imports_of(path):
    tree = ast.parse(path.read_text())
    imported = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imported.add(node.module.split(".")[0])
    return imported


def handler_modules_imported_at_module_level(path):
    return {
        module_name
        for module_name in module_level_imports_of(path)
        if module_name.endswith("_handler")
    }


def test_no_dispatcher_imports_a_module_too_expensive_for_every_call():
    too_expensive = (
        MODULES_TOO_EXPENSIVE_FOR_EVERY_TOOL_CALL
        | MODULES_TOO_EXPENSIVE_FOR_A_SYS_PATH_BOOTSTRAP
    )
    offenders = {
        str(path.relative_to(HOOKS_ROOT)): sorted(
            module_level_imports_of(path) & too_expensive
        )
        for path in DISPATCHER_SOURCES
        if module_level_imports_of(path) & too_expensive
    }
    assert not offenders, (
        "a dispatcher runs as a fresh interpreter on every matching tool call, so a "
        "module-level import of these costs real latency every time; pathlib alone "
        "cost 7ms of the 29ms a PreToolUse invocation took where os.path does the "
        f"same job with modules the interpreter already loaded: {offenders}"
    )


def test_dispatchers_defer_handler_imports_until_a_matcher_selects_one():
    offenders = {
        str(path.relative_to(HOOKS_ROOT)): sorted(
            handler_modules_imported_at_module_level(path)
        )
        for path in DISPATCHER_SOURCES
        if handler_modules_imported_at_module_level(path)
    }
    assert not offenders, (
        "a dispatcher imports every handler it can route to, but a given tool call "
        "matches at most a couple of them, so eager imports make a Read pay for the "
        "Bash, Edit, Skill and Agent handlers it will never run. Name the module in "
        f"HookHandler(handler_module_name=...) and let run_handlers import it: {offenders}"
    )


def test_hook_dispatch_carrier_classes_survive_without_dataclasses():
    program = (
        f"import sys; sys.path.insert(0, {str(HOOK_DISPATCH_SOURCE.parent)!r});"
        "import hook_dispatch as d;"
        "r = d.HandlerResult(decision='deny', reason='x');"
        "h = d.HookHandler(handle=lambda payload: r, tool_matcher='Bash');"
        "o = d.run_handlers({'tool_name': 'Bash'}, [h]);"
        "print(o.decision, o.reason, d.HandlerResult().additional_context == '',"
        " d.MergedHookOutcome().additional_context_fragments == [])"
    )
    completed = subprocess.run(
        [sys.executable, "-c", program],
        capture_output=True,
        text=True,
        timeout=HOOK_SUBPROCESS_TIMEOUT_SECONDS,
    )
    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.strip() == "deny x True True"

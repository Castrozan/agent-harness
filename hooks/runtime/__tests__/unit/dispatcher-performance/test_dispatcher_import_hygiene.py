import sys

import pytest
from dispatcher_import_measurement import (
    HANDLERS_THAT_RUN_ON_EVERY_PRE_TOOL_USE_CALL,
    HOOKS_ROOT,
    INTERPRETER_STARTUP_MODULES,
    STDLIB_MODULES_TOO_EXPENSIVE_FOR_EVERY_TOOL_CALL,
    modules_imported_by_invocation,
)


@pytest.fixture(scope="module")
def modules_a_read_tool_call_imports():
    return modules_imported_by_invocation("pre-tool-use/Read")


@pytest.mark.parametrize(
    ("invocation_name", "avoided_modules", "why_it_is_too_expensive"),
    [
        (
            "pre-tool-use/Read",
            STDLIB_MODULES_TOO_EXPENSIVE_FOR_EVERY_TOOL_CALL,
            "PreToolUse is registered for every tool, so a plain Read pays for "
            "whatever it imports; pathlib alone drags in urllib.parse, ipaddress "
            "and fnmatch and cost 7ms of a 29ms invocation",
        ),
        (
            "pre-tool-use/Bash",
            STDLIB_MODULES_TOO_EXPENSIVE_FOR_EVERY_TOOL_CALL,
            "a Bash call selects four more guards than a Read does, and one "
            "pathlib bootstrap among them cost 9ms of every shell command",
        ),
        (
            "post-tool-use/Edit",
            STDLIB_MODULES_TOO_EXPENSIVE_FOR_EVERY_TOOL_CALL
            | {"subprocess", "tempfile"},
            "an Edit that no formatter or linter covers runs no subprocess, so it "
            "should not pay for subprocess, its selectors and signal, nor for "
            "tempfile and the shutil behind it",
        ),
    ],
)
def test_a_tool_call_skips_the_modules_too_expensive_for_it(
    invocation_name, avoided_modules, why_it_is_too_expensive
):
    offenders = sorted(
        modules_imported_by_invocation(invocation_name) & avoided_modules
    )
    assert not offenders, (
        f"{why_it_is_too_expensive}. Import them where the work happens or "
        f"bootstrap sys.path with os.path instead: {offenders}"
    )


def test_a_read_tool_call_imports_no_handler_it_cannot_run(
    modules_a_read_tool_call_imports,
):
    imported_handlers = {
        module_name
        for module_name in modules_a_read_tool_call_imports
        if module_name.endswith("_handler")
    }
    offenders = sorted(
        imported_handlers
        - HANDLERS_THAT_RUN_ON_EVERY_PRE_TOOL_USE_CALL
        - {"saved_command_output_read_guard_handler"}
    )
    assert not offenders, (
        "only the matcher-less guards and the saved command output guard can run "
        "on a Read, so every other handler imported here is dead weight the tool call paid for. Keep the "
        "handler table on HookHandler(handler_module_name=...) so run_handlers "
        f"imports a handler only once its matcher selects it: {offenders}"
    )


def test_the_hooks_import_nothing_outside_the_standard_library(
    modules_a_read_tool_call_imports,
):
    hook_module_names = {
        source_path.stem
        for source_path in HOOKS_ROOT.rglob("*.py")
        if "__pycache__" not in source_path.parts
    }
    third_party = sorted(
        module_name
        for module_name in modules_a_read_tool_call_imports
        if module_name.split(".")[0] not in sys.stdlib_module_names
        and module_name.split(".")[0] not in hook_module_names
        and module_name not in INTERPRETER_STARTUP_MODULES
        and not module_name.startswith("_")
    )
    assert not third_party, (
        "a third-party import costs a package directory walk on top of its own "
        "load, in a process that has milliseconds to live and runs on every tool "
        "call; it also ties the hooks to a python environment rather than the "
        f"bare interpreter run-hook.sh pins: {third_party}"
    )

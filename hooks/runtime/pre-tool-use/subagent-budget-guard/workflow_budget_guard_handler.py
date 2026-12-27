from __future__ import annotations

import sys
from pathlib import Path

_MODULE_DIRECTORY = Path(__file__).resolve().parent
for _shared_module_candidate_directory in [_MODULE_DIRECTORY] + [
    ancestor / "common" for ancestor in _MODULE_DIRECTORY.parents
]:
    _shared_module_candidate_path = str(_shared_module_candidate_directory)
    if (
        _shared_module_candidate_directory.is_dir()
        and _shared_module_candidate_path not in sys.path
    ):
        sys.path.insert(0, _shared_module_candidate_path)

import workflow_script_budget_prelude  # noqa: E402
from hook_dispatch import HandlerResult  # noqa: E402

WORKFLOW_TOOL_NAME = "Workflow"
WORKFLOW_AGENT_CEILING = 64
WORKFLOW_OUTPUT_TOKEN_CEILING = 400_000
WORKFLOW_SOURCE_KEYS = ("script", "scriptPath", "name")
SAVED_WORKFLOW_DIRECTORY = Path(".claude") / "workflows"


def _read_workflow_file(workflow_path):
    try:
        return workflow_path.read_text()
    except OSError:
        return None


def _saved_workflow_source(workflow_name, working_directory):
    for workflows_root in (Path(working_directory), Path.home()):
        saved_workflow_source = _read_workflow_file(
            workflows_root / SAVED_WORKFLOW_DIRECTORY / f"{workflow_name}.js"
        )
        if saved_workflow_source is not None:
            return saved_workflow_source
    return None


def resolve_workflow_source(tool_input, working_directory):
    inline_script = tool_input.get("script")
    if inline_script:
        return inline_script
    script_path = tool_input.get("scriptPath")
    if script_path:
        return _read_workflow_file(Path(script_path).expanduser())
    workflow_name = tool_input.get("name")
    if not workflow_name:
        return None
    return _saved_workflow_source(workflow_name, working_directory)


def refuse(message):
    return HandlerResult(decision="deny", reason=message, system_message=message)


def unresolvable_source_message():
    return (
        "BLOCKED: the workflow budget guard could not read this workflow's script, so it cannot "
        "bound it. Pass the script inline through 'script', or through a readable 'scriptPath'."
    )


def bypassing_constructs_message(construct_names):
    return (
        f"BLOCKED: this workflow script uses {', '.join(construct_names)}, which can reach the "
        f"unbounded agent() around the budget guard's ceiling. Call agent(), parallel() and "
        f"pipeline() directly, and run a child workflow's steps inline instead of through workflow()."
    )


def missing_meta_message():
    return (
        "BLOCKED: the workflow script has no 'export const meta = {...}' declaration, so the "
        "budget guard has nowhere to install its ceiling. Begin the script with that declaration."
    )


def ceilings_context():
    return (
        f"The workflow budget guard bounds this run to {WORKFLOW_AGENT_CEILING} agent() calls and "
        f"{WORKFLOW_OUTPUT_TOKEN_CEILING} Opus-equivalent output tokens (Haiku output weighted 0.025, Sonnet 0.5); past either, agent() throws and the "
        f"refusal appears in the run log, so report any work it cut short."
    )


def unguardable_script_message(unguarded_script):
    bypassing_constructs = workflow_script_budget_prelude.prelude_bypassing_constructs(
        unguarded_script
    )
    if bypassing_constructs:
        return bypassing_constructs_message(bypassing_constructs)
    if workflow_script_budget_prelude.meta_declaration_end(unguarded_script) is None:
        return missing_meta_message()
    return None


def unguarded_script_or_refusal(hook_input, tool_input):
    workflow_source = resolve_workflow_source(
        tool_input, hook_input.get("cwd") or str(Path.cwd())
    )
    if workflow_source is None:
        return None, unresolvable_source_message()
    unguarded_script = workflow_script_budget_prelude.script_without_budget_prelude(
        workflow_source
    )
    return unguarded_script, unguardable_script_message(unguarded_script)


def guarded_tool_input(tool_input, unguarded_script):
    guarded_input = {
        key: value
        for key, value in tool_input.items()
        if key not in WORKFLOW_SOURCE_KEYS
    }
    guarded_input["script"] = workflow_script_budget_prelude.script_with_budget_prelude(
        unguarded_script, WORKFLOW_AGENT_CEILING, WORKFLOW_OUTPUT_TOKEN_CEILING
    )
    return guarded_input


def workflow_tool_input(hook_input):
    return hook_input.get("tool_input", {}) or {}


def handle(hook_input):
    if hook_input.get("tool_name", "") != WORKFLOW_TOOL_NAME:
        return None
    tool_input = workflow_tool_input(hook_input)
    unguarded_script, refusal_message = unguarded_script_or_refusal(
        hook_input, tool_input
    )
    if refusal_message is not None:
        return refuse(refusal_message)
    return HandlerResult(
        additional_context=ceilings_context(),
        updated_input=guarded_tool_input(tool_input, unguarded_script),
    )

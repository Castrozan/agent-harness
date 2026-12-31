from __future__ import annotations

EDITING_TOOL_NAMES = ("Edit", "Write")


def handle(hook_input: dict):
    import json

    from direct_program import DirectProgram
    from hook_dispatch import HandlerResult, requested_hook_surface

    program = DirectProgram(
        ["replay-hook", requested_hook_surface()],
        json.dumps(_event(hook_input)),
        keeps_errors=True,
    )

    def finish() -> HandlerResult | None:
        exit_status, context, problem = program.finish()
        if exit_status != 0:
            raise RuntimeError(problem.strip())
        return HandlerResult(additional_context=context.strip()) if context.strip() else None

    return finish


def _event(hook_input: dict) -> dict:
    from codex_tool_payload import matchable_tool_names
    from shell_command_windows import background_task_id

    event = {key: value for key, value in hook_input.items() if key != "tool_response"}
    if not str(hook_input.get("hook_event_name", "")).startswith("PostToolUse"):
        return event
    event["background_task"] = background_task_id(hook_input)
    names = matchable_tool_names(hook_input.get("tool_name", "") or "")
    if any(name in EDITING_TOOL_NAMES for name in names):
        from changed_file_paths import collect_changed_file_paths

        event["changed_paths"] = "\n".join(collect_changed_file_paths(hook_input))
    return event

# Shared hook policy and native contracts

Rulesync generates the Claude, Codex and OpenCode registrations from one declarative source. The shared Python runtime
owns policy, handler ordering and outcome merging, while each native transport owns its tool names, argument fields and
response formats, so changing a policy does not mean reproducing its logic in every harness. Arbitrary MCP arguments and
nested tool values stay opaque: transports translate only fields of a verified native tool schema. A denied operation
carries its reason and cannot carry an input rewrite; a rewrite requires an explicit allow.

## Compiled runner

`flat-hook-scripts-directory.nix` builds one executable, `run-hook`, that embeds the interpreter, the standard library
modules hooks import and their C extensions. Every harness calls `run-hook <module> [args]`, for example
`run-hook pre-tool-use-dispatcher --surface=claude`, so a hook starts without a shell wrapper or `site`.

Hook modules load by name from this checkout, so an edit applies on the next tool call without a rebuild. Module names
must stay unique across `runtime/`, `integrations/opencode/policy-transport/` and `../servants/`. Editing
`compiled-runner/` or a pinned tool still needs a rebuild.

A broken edit does not open a guard. The build embeds the hook modules it saw; when a live one fails to import, is empty
or is missing, the whole event reruns from that last built copy and stderr names the broken file. A module that imports
cleanly but decides wrongly, or that calls `os._exit` while loading, is not detected.

`cached_regular_expressions.py` stands in for `re` inside the runner. It loads compiled patterns from the user's cache
and reaches the standard compiler only for a pattern it has not seen. A handler may return a callable instead of a
result; `hook_dispatch` calls it after starting the other handlers, so a guard that waits on another process does not hold
them up.

## Capability limits

| Harness | Integration | Supported behavior |
| --- | --- | --- |
| Claude Code | Rulesync native command hooks | Session context, tool decisions and rewrites, tool feedback, reply continuation |
| Codex | Rulesync native command hooks | Session context, tool decisions and rewrites, tool feedback, reply continuation |
| OpenCode | Rulesync V2 plugin and schema transport | Session context, tool decisions and rewrites, post-tool context, reply continuation |
| Pi | Agent Plugins loader and native reply extension | Shared skills and MCP; bounded reply continuation and the dotfiles commit gate through native extensions |

The generated OpenCode V2 plugin does not consume pre-tool `additionalContext`. Pi's portable plugin loader does not
execute command hooks. Copying a hook file into a complete plugin does not extend a loader's capabilities, and a
registration check alone cannot prove a harness interpreted a response: a new capability needs a native acceptance test
of the receiving runtime, including denied side effects, input rewrites, context delivery and continuation bounds.

## Dependency choice

Rulesync and the shared policy runtime keep their responsibilities. The public `agent-hooks` Python package covers Claude
and Codex only, so it replaces no native edge. `@hsingjui/pi-hooks` 0.0.2 supplies the missing Pi JSON lifecycle bridge,
but its timeout terminates only the shell and leaves descendants alive, and it accumulates output without a bound, so it
cannot replace a deployed integration until those limits pass. A dependency change needs native SDK verification of the
pinned package.

Codex's private app-server sends diagnostics to a bounded sink rather than the terminal its remote TUI owns. The launcher
owns that descriptor and teardown; hook policy cannot repair a backend that shares the terminal's stderr.

Native protocols: [Codex hooks](https://learn.chatgpt.com/docs/hooks),
[Claude Code hooks](https://code.claude.com/docs/en/hooks),
[OpenCode plugins](https://github.com/anomalyco/opencode/tree/dev/packages/plugin) and
[Pi extensions](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/extensions.md).

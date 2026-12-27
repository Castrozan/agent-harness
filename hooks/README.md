# Hooks

Rulesync writes each harness's registrations from `agent-instructions/rulesync/hooks/`. Edits to the Python here apply
at the next tool call, except in `compiled-runner/`, which needs a rebuild. Try one with `run-hook <module> [args]`,
such as `run-hook pre-tool-use-dispatcher --surface=claude`.

- Module names are unique across `runtime/`, `integrations/opencode/policy-transport/` and `../servants/`.
- When a module fails to import, the event reruns from the last built copy and stderr names the file. One that imports but decides wrongly is not caught.
- A handler that waits returns a callable, so the others are not held up.
- `systemMessage` reaches only the human; the model reads `additionalContext` and the reason of a denial or block. A rewrite needs an explicit allow.
- OpenCode drops pre-tool `additionalContext` and allows one correction after a reply. Pi runs no command hooks. Codex sends writes as `apply_patch`.

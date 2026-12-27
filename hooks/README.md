# Hooks

Rulesync writes each harness's registrations from `agent-instructions/rulesync/hooks/`; the Python here owns policy, order
and merging. Edits apply at the next tool call, except in `compiled-runner/` or a pinned tool, which need a rebuild. Try
one with `run-hook <module> [args]`, such as `run-hook pre-tool-use-dispatcher --surface=claude`.

- Module names are unique across `runtime/`, `integrations/opencode/policy-transport/` and `../servants/`.
- When a module fails to import, is empty or is missing, the event reruns from the last built copy and stderr names the
  file. A module that imports but decides wrongly is not caught.
- A handler that waits returns a callable, so the others are not held up.
- `systemMessage` reaches only the human. The model reads `additionalContext`, sent with `hookEventName`, and the reason
  of a denial or block, which on `Stop` costs a model turn.
- A denial cannot also rewrite input, and a rewrite needs an explicit allow.
- OpenCode drops pre-tool `additionalContext` and allows one correction after a reply. Pi runs no command hooks. Codex
  sends writes as `apply_patch`, and its wrapper already passes sandbox and approval flags: passing one again is an error.
- A registration proves nothing: try the denial, rewrite or context in the harness itself.

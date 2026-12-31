# Hooks

Rulesync writes each harness's registrations from `agent-instructions/rulesync/hooks/`. Edits to the Python here apply
at the next tool call, except in `compiled-runner/`, which needs a rebuild. Try one with `run-hook <module> [args]`.

- Module names are unique across `runtime/`, `integrations/opencode/policy-transport/` and `../servants/`.
- A handler that waits returns a callable, so the others are not held up.
- Each program start costs 4 to 20 ms. Use `DirectProgram` and `git_program()`, and keep `subprocess` and `hashlib` out
  of what every tool call imports.
- After a shell command, only the dotfiles trees that git's file monitor reports as changed are scanned.
- `systemMessage` reaches only the human; the model reads `additionalContext` and the reason of a denial or block.
- OpenCode drops pre-tool `additionalContext` and allows one correction after a reply. Pi runs no command hooks.

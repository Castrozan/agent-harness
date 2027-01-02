# Hooks

Rulesync writes each harness's registrations from `agent-instructions/rulesync/hooks/`. Edits to the Python here apply
at the next tool call, except in `compiled-runner/`, which needs a rebuild. Try one with `run-hook <module> [args]`.

- Module names are unique across `runtime/`, `integrations/opencode/policy-transport/` and `../servants/`.
- A handler that waits returns a callable, so the others are not held up.
- Each program start costs 4 to 20 ms. Use `DirectProgram` and `git_program()`, and keep `subprocess` and `hashlib` out
  of what every tool call imports.
- Agents' edits commit themselves in every repository. After a shell command, git's file monitor names the changed
  dotfiles trees; any other repository is compared before and after, only when the command runs in it or names it.
- Killing Git outright leaves its `index.lock` behind, which blocks that repository. Read with `--no-optional-locks`,
  and stop a write with `SIGTERM` well inside the 15 seconds a hook gets.
- `systemMessage` reaches only the human; the model reads `additionalContext` and the reason of a denial or block.
- OpenCode drops pre-tool `additionalContext` and allows one correction after a reply. Pi runs no command hooks.

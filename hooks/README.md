# Hooks

Rulesync writes each harness's registrations from `agent-instructions/rulesync/hooks/`. Edits to the Python here apply
at the next tool call, except in `compiled-runner/`, which needs a rebuild. Try one with `run-hook <module> [args]`.

- Module names are unique across `runtime/`, `integrations/opencode/policy-transport/` and `../servants/`.
- A handler that waits returns a callable, so the others are not held up.
- Each program start costs 4 to 20 ms. Use `DirectProgram` and `git_program()`, and keep `subprocess` and `hashlib` out
  of what every tool call imports.
- Agents' edits commit themselves in every repository. A shell command is compared before and after in each repository it
  runs in or names, and in the dotfiles trees after it. `watched_working_trees.py` keeps each tree's uncommitted paths in
  its Git directory and asks Git's own file monitor what changed since: nothing changed costs no `git status`, a few
  paths or a commit cost one limited to them, and an ignore rule or a missing monitor costs a full one. On Linux the
  monitor needs Git 2.55 and loses track of new and moved folders, so any change costs a full one and a folder a restart.
- A background command's changes commit at its session's next command once its output ends with the harness's exit line, or
  when the turn ends.
- Killing Git outright leaves its `index.lock` behind, which blocks that repository. Read with `--no-optional-locks`,
  and stop a write with `SIGTERM` well inside the 15 seconds a hook gets.
- `systemMessage` reaches only the human; the model reads `additionalContext` and the reason of a denial or block.
- OpenCode drops pre-tool `additionalContext` and allows one correction after a reply. Pi runs no command hooks.

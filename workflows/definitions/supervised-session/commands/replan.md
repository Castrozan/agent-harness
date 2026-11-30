The owner of a running work session changed direction. Revise the task board so the session follows the new direction.

Read `$pick.output.replan_path`. It holds the owner's words, the session goal and the board with every task's state.
Open a project file only when the change cannot be planned without it.

Return a patch that changes only what the new direction touches.

- `drop`: ids of tasks that no longer apply and are not done.
- `revise`: tasks whose brief must change. Give the full new `brief`, plus `title`, `check` or `files` when those
  change. Revising a done task reopens it, so use this when finished work must be undone or changed.
- `add`: new tasks. Each needs an `id` (N1, N2 and so on), a `title`, a `brief` that a worker who sees nothing else can
  follow, `files` listing every file it edits with its test file, one plain `check` command with no shell operators
  (empty when nothing can prove the task), and `depends_on` naming any board or new task that edits the same file or
  must finish first. Add a `question` only for a choice the project rules reserve for the owner.
- `decisions`: only choices the owner could have expected to be asked about and that a project rule let you settle,
  each with its task and rule. Following the owner's new direction is not a decision.
- `limits`: only new actions the rules forbid without the owner, each with its rule. Never a question.

Use empty lists for the parts that do not apply.

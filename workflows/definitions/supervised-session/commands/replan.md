### Follow a change of direction

The owner of a running work session changed direction. Revise the task board so the session follows the new direction.

Read `$pick.output.replan_path`. It holds the owner's words, the session goal and the board with every task's state.
Open a project file only when the change cannot be planned without it.

### Patch

Return a patch that changes only what the new direction touches, with empty lists for the parts that do not apply.

Put in `drop` the ids of tasks that no longer apply and are not done. Put in `revise` the tasks whose brief must change,
with the full new `brief` plus `title`, `check` or `files` when those change; leave an unchanged `title` or `check` an
empty string and unchanged `files` an empty list. Revising a done task reopens it, so use this when finished work must
be undone or changed.

Put new tasks in `add`, numbering their ids N1, N2 and so on. Give each a `title` and a `brief` that a worker who sees
nothing else can follow. List in `files` every file it edits with its test file. Give it one plain `check` command with
no shell operators, empty when nothing can prove the task. Name in `depends_on` any board or new task that edits the
same file or must finish first. Add a `question` only for a choice the project rules reserve for the owner; otherwise
leave its `question` text, `recommendation` and `why` empty and its `options` an empty list.

Record in `decisions` only choices the owner could have expected to be asked about and that a project rule let you
settle, each with its task and rule; following the owner's new direction is not a decision. Record in `limits` only new
actions the rules forbid without the owner, each with its rule, never a question.

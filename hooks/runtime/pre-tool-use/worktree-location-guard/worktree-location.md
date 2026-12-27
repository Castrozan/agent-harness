# A worktree was placed outside the repository

Nothing ignores or cleans up a worktree outside the repo. Create it under `.worktrees/<branch>`, which the ignore rules
already cover:

    git worktree add .worktrees/<branch> -b <branch>

The built-in `.claude/worktrees/` path is accepted too. For a sanctioned exception, prefix the command with
`WORKTREE_OUTSIDE_REPOSITORY_SANCTIONED=1`.

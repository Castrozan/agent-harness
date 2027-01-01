# Worktree outside the repository

Nothing ignores or cleans it up there. Run `git worktree add -b <branch> .worktrees/<branch> origin/main`;
`.claude/worktrees/` also passes. Prefix a sanctioned exception with `WORKTREE_OUTSIDE_REPOSITORY_SANCTIONED=1`.

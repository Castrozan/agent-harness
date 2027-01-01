# Worktree outside the repository

Nothing ignores or cleans it up there. Run `mkdir -p .worktrees`, then on a Mac `git sap new -b <branch>
.worktrees/<branch> origin/main`, which starts with a warm build, and elsewhere `git worktree add -b <branch>
.worktrees/<branch> origin/main`. `.claude/worktrees/` also passes. Prefix a sanctioned exception with
`WORKTREE_OUTSIDE_REPOSITORY_SANCTIONED=1`.

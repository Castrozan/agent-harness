### Worktrees

Create `.worktrees/<branch>` from a fresh `origin/main`, without `/` in the branch name. On a Mac run `mkdir -p
.worktrees && git sap new -b <branch> .worktrees/<branch> origin/main`, not `git worktree add`: it starts with a warm
build, which took the avatar's first build from 92 to 19 seconds, and without the folder it silently starts cold. Never
copy a Cargo `target` by hand, because Cargo then misses edits to embedded files.

Git refuses to move or remove a worktree with submodules: once its commits are upstream, delete the directory and run
`git worktree prune`.

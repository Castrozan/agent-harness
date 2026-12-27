### Worktrees

Create `.worktrees/<branch>` from a fresh `origin/main`, without `/` in the branch name. On a Mac
`git sap new -b <branch> .worktrees/<branch> origin/main` starts with a warm build; never copy a Cargo `target` by hand,
because Cargo then misses edits to embedded files.

An edit missing from the main checkout is usually in a sibling worktree. Git refuses to move or remove a worktree with
submodules: once its commits are upstream, delete the directory and run `git worktree prune`.

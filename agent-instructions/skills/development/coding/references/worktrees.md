### Creating

Fetch, then create `.worktrees/<branch>` from `origin/main`, without `/` in the branch name. On a Mac
`git sap new -b <branch> .worktrees/<branch> origin/main` starts with a warm build. Never copy a Cargo `target` by hand:
Cargo then misses edits to embedded files.

### Working

Once isolated, never commit to main or switch branches in the main checkout. An edit missing from the main checkout is
usually in a sibling worktree; it is someone's work, so read it and leave it. Give provider commands the repository and
branch explicitly, because their defaults can pick another inside a worktree.

Git refuses to move or remove a worktree with submodules: once its commits are upstream, delete the directory and run
`git worktree prune`. Keep it while its pull request is open.

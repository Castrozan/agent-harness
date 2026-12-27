---
name: worktrees
---

### Creating

Fetch latest main, then create the worktree at `.worktrees/<branch>`; see `git worktree add --help` for syntax. Avoid
branch names containing `/`, which nest directories. Claude Code's built-in `--worktree` flag and EnterWorktree and
ExitWorktree tools give a throwaway branch under `.claude/worktrees/<name>`; use the manual workflow for persistent
worktrees, several simultaneous branches or PR work.

A worktree never lives outside its repository, because a sibling checkout is a stray copy nothing ignores or cleans up.
A pre-tool-use guard refuses a bare name, `../<name>`, an absolute path and anything under `/tmp`. Only for a genuinely
sanctioned exception prefix the command with `WORKTREE_OUTSIDE_REPOSITORY_SANCTIONED=1`. Never read the absence of a
refusal as permission.

Relocate a stray worktree with `git worktree move`, except where the repo carries submodules: Git refuses to move or
remove that worktree. Delete its directory and run `git worktree prune`, after confirming its commits are ancestors of
the upstream branch and its submodules are clean.

### Traps

Run proposal commands against the explicitly resolved upstream repository and source branch: a provider CLI's defaults
can select another host or branch inside a worktree.

Never run `git checkout` or `git switch` in the main repo; it stays on its current branch. All branch work happens inside
the worktree, bound to one branch. If its directory is deleted mid-session, recreate it rather than silently falling
back to main. Never commit to main when worktree isolation was requested; this is the most common failure.

After the PR is merged or pending review, return to the main workspace and rebuild. Keep the worktree locally for
follow-up work during review.

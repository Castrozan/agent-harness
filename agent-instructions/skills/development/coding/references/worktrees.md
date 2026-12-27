---
name: worktrees
---

### Creating

Fetch latest main, then create the worktree at `.worktrees/<branch>`. On a Mac run
`git sap new -b <branch> .worktrees/<branch> origin/main`, whose first build starts warm from the last built worktree;
elsewhere use `git worktree add`. Never copy a Cargo `target` by hand: Cargo then misses edits to embedded files. Avoid
`/` in branch names, which nests directories. Claude Code's `--worktree` flag and EnterWorktree and ExitWorktree tools make a
throwaway branch under `.claude/worktrees/<name>`; use the manual workflow for persistent worktrees, several
simultaneous branches or PR work.

A worktree never lives outside its repository: a sibling checkout is a stray copy nothing ignores or cleans up. A
pre-tool-use guard refuses a bare name, `../<name>`, an absolute path and anything under `/tmp`. Only for a genuinely
sanctioned exception prefix the command with `WORKTREE_OUTSIDE_REPOSITORY_SANCTIONED=1`; never read the absence of a
refusal as permission. Relocate a stray worktree with `git worktree move`, except where the repo carries submodules:
Git then refuses to move or remove it. Delete the directory and run `git worktree prune`, after confirming its commits
are ancestors of the upstream branch and its submodules are clean.

### Traps

When someone's edit is missing from the main checkout, search every worktree for it. Uncommitted state in a sibling is
someone else's work: read it, never revert it.

Run proposal commands against the explicitly resolved upstream repository and source branch: provider CLI defaults can
select another host or branch inside a worktree. Never run `git checkout` or `git switch` in the main repo. All branch
work happens inside the worktree, bound to one branch. If its directory is deleted mid-session, recreate it rather
than falling back to main. Never commit to main when worktree isolation was requested; this is the most common
failure. After the PR is merged or pending review, return to the main workspace and rebuild, keeping the worktree for
follow-up.

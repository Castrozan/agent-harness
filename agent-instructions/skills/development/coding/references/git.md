---
name: git
---

### Before a mutation

Load the [forge skill](../../forge/SKILL.md) for pull requests, merge requests, reviews or hosted CI. Establish the
intended repository, then inspect status, staged and unstaged diffs and recent history for the commit convention. Read
actual diffs; filenames and summaries do not show what a commit contains. Keep every operation scoped to the intended
repository, since the shell can drift between working directories.

### Commit and stage

Follow the repository's convention; for Conventional Commits write `type(scope): subject` in imperative mood,
lowercase, no period, at most 72 characters, with a body when the change is non-obvious or breaks something. Harness
provenance and commit trailers are hook-owned: never write, copy or edit them by hand.

Stage only explicit task-owned paths, never the whole tree, and check the staged diff right before committing. In a
shared index, commit with explicit pathspecs so a peer's add cannot be swallowed into your commit. Before
`git commit --amend`, verify `HEAD` is still your own commit: a peer may have committed since.

Never stage unrelated files, commit secrets, overwrite peer work, or retry a failed Git operation by broadening its
scope. Verify the resulting commit before reporting success. For exploratory history search read [history](history.md).

---
name: git
---

### Before a mutation

Load the [forge skill](../../forge/SKILL.md) for pull requests, merge requests, reviews or hosted CI. Establish the
intended repository, then inspect status, staged and unstaged diffs and enough recent history to learn the commit
convention. Read actual diffs; filenames and summaries do not show what a commit contains. Keep every operation scoped
to the intended repository, since the shell can drift between working directories.

### Commit

Follow the repository's convention. For Conventional Commits write `type(scope): subject` in imperative mood, lowercase,
no period, at most 72 characters, with a body when the change is non-obvious, combines concerns or breaks something.
Commit cohesive changes in small units that can be reverted independently. Harness provenance and commit trailers are
hook-owned: never write, copy or edit them by hand.

### Stage

Stage only explicit task-owned paths, never the whole tree, and check the staged diff right before committing. In a
shared index, commit with explicit pathspecs so a peer's add cannot be swallowed into your commit. Read
[knowledge](knowledge.md) for the concurrency traps, including amending. Never stage unrelated files, commit secrets,
overwrite peer work, or retry a failed Git operation by broadening its scope. Verify the actual diff and resulting commit
before reporting success.

### History

Use `git-history` for exploratory searches and read [history](history.md); for one targeted lookup use the direct Git
command.

---
name: coding
description: Write or fix code; commits, Git history, parallel branches.
---

### Changing code

Read `architecture` before moving a structural boundary or changing who owns state or failure.

### Commits and history

Follow the repository's convention, otherwise Conventional Commits: imperative, lowercase, no period, at most 72
characters. Peers share the index: commit explicit pathspecs, and check that `HEAD` is still yours before `--amend`.

Search history with `git-history dump`, then grep the file `git-history path` prints, several keywords at once; `--layer
2` holds full patches. Never use `git log --grep` or `-G`, even once: each rescans everything.

### Chapters

Read [worktrees](references/worktrees.md) before isolating work, [swarm](references/swarm.md) before giving a decided
change to parallel engineers, and [state machines](references/state-machines.md) before auditing implicit state.

---
name: coding
description: Write or fix code; commits, Git history, worktrees.
---

### Changing code

Read `architecture` before moving a structural boundary or changing who owns state or failure. Use complete descriptive
names, keep frameworks and transports at the edge, and extract a shared rule only after repeated use.

### Commits and history

Follow the repository's convention, otherwise Conventional Commits: imperative, lowercase, no period, at most 72
characters. Peers share the index: commit explicit pathspecs, and check that `HEAD` is still yours before `--amend`.

To find past changes run `git-history dump`, then grep the file `git-history path` prints, several keywords at once;
`--layer 2` holds full patches. Repeated `git log --grep` or `-G` rescans every object each time.

### Chapters

Read [worktrees](references/worktrees.md) before isolating work, [swarm](references/swarm.md) before giving a decided
change to parallel engineers, and [state machines](references/state-machines.md) before auditing implicit state.

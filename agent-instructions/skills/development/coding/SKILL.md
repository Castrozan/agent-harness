---
name: coding
description: Write, fix or audit code; commits, Git history, worktrees, swarms.
---

### Before changing

Read `architecture` before moving a structural boundary or changing who owns state or failure. Before optimizing, fix
the workload, metric and baseline, and compare the changed path before and after. Use complete descriptive names, keep
frameworks and transports at the edge, and extract a shared rule only after repeated use.

### Commits

Follow the repository's convention, otherwise Conventional Commits: imperative, lowercase, no period, at most 72
characters. Peers share the index: commit explicit pathspecs, and check that `HEAD` is still yours before `--amend`.
Hooks own provenance trailers. Never answer a failed Git operation by broadening its scope.

### Finding past changes

Never loop `git log --grep` or `-G`: each call rescans every object. Run `git-history dump`, then grep the file that
`git-history path` prints, several keywords at once; add `--layer 2` for full patches. Paths find more than messages do.

### Chapters

Read [worktrees](references/worktrees.md) before isolating work, [swarm](references/swarm.md) before giving a decided
change to parallel engineers, and [state machines](references/state-machines.md) before auditing implicit state.

---
name: coding
description: Implement and evolve code safely. Use for coding, fixes, implicit state audits, commits, Git history or parallel branch work.
---

### Before changing

Read `architecture` before moving a structural boundary, adding a module or service, or changing who owns state or
failure. Before optimizing, fix the workload, metric, baseline and target, and compare the changed path before and after.

### Chapters

Read [git](references/git.md) before staging or committing, [worktrees](references/worktrees.md) before isolating
parallel work, and [history](references/history.md) before searching past changes with `git-history`. Read
[swarm](references/swarm.md) before fanning a decided change out to parallel engineers with `swarm-batch-gate` and
`swarm-differential-check`, and [state machines](references/state-machines.md) before auditing implicit state or turning
flags and async phases into an explicit machine.

---
name: ci
description: Diagnose, speed up, secure, write or watch CI in any repository. Load before investigating slow, red or flaky checks, GitHub Actions or pipelines, editing workflow files, caching or runners, or waiting after a push.
---

### Platform

Use GitHub Actions on GitHub's own runners. Do not propose or evaluate a hosted CI service or rented runners. A
repository already on GitLab CI stays there: these principles apply, but `ci-audit` cannot read it.

### Measure first

Run `ci-audit` before proposing a change. Take the biggest of waiting, setup and working, then open a log of the slowest
job and fix the cause you read there. A slow test step is often a build: compare the time the tests report with the time
the step took.

### Checks outrank speed

Get Lucas's word before a check is removed, skipped, narrowed, made optional or moved out of the pull request path. The
same holds for dropping an operating system and for adding a retry or a wider timeout. Tell him what would no longer be
caught.

### Proving a change

Open one pull request per change. Compare finished first attempts of the same workflow, giving the median and run count
before and after, and confirm the same number of tests ran. Until real runs show a saving, call it expected.

### Chapters

Read [speed](references/speed.md) before changing how long CI takes, and [tests](references/tests.md) before writing or
repairing tests that run there. Read [workflows](references/workflows.md) before editing a workflow file, and
[watching](references/watching.md) before waiting for a run, a merge or a deploy.

### Delegating the diagnosis

When logs would flood this session or several repositories need auditing, send the `ci-specialist` subagent one
repository each. It measures and reports; decisions and changes stay with you.

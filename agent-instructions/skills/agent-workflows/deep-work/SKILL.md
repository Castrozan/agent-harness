---
name: deep-work
description: Keep big work on disk so it survives compaction and new sessions.
---

### Workspace

Create `.deep-work/<task>/`, ignored by Git, with `prompts.md` for every user prompt verbatim, `plan.md` for phases and
their state, `progress.md` for finished work, decisions, changed files, base revision and verification, and `context.md`
for requirements and findings that are expensive to rediscover. No raw dumps.

Write after each user prompt and phase, not at the end. After a start or compaction read it before continuing, and never
ask the user to repeat what it holds. A fresh agent must be able to continue from disk alone.

`HEARTBEAT.md` at the worktree root says what is active; `orchestrator heartbeat file --help` gives its form. Remove
both once the work is delivered. Report a workspace idle for two days, never resume or delete it silently.

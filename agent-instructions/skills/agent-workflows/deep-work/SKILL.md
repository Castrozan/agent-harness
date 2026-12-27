---
name: deep-work
description: Keep big work on disk across sessions.
---

### Workspace

Create `.deep-work/<task>/`, ignored by Git: `prompts.md` with every user prompt verbatim, `plan.md` with phases and
their state, `progress.md` with finished work, decisions, changed files, base revision and verification, `context.md`
with findings that are expensive to rediscover. Write after each prompt and phase, so a fresh agent can continue from
disk alone, and read it before continuing after a start or compaction.

`HEARTBEAT.md` at the worktree root says what is active, in the form of `orchestrator heartbeat file --help`. Remove
both after delivery. Report a workspace idle for two days; never resume or delete it silently.

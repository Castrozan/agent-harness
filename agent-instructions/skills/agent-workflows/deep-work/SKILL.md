---
name: deep-work
description: Keep big work on disk across sessions.
---

### Workspace

Create `.deep-work/<task>/`, ignored by Git: `plan.md` with phases and their state, `progress.md` with finished work,
decisions, changed files, base revision and verification, `context.md` with findings costly to rediscover and
conclusions the user never answered. Write after each prompt and phase.

Never copy prompts: Wellkept saves each one, after the reply it answered, in `~/.local/state/wellkept/SESSION.md`. List
the file of every session that worked on the task in `progress.md`, and read them when you resume it.

`HEARTBEAT.md` at the worktree root says what is active, in the form of `orchestrator heartbeat file --help`. Remove
both after delivery. Report a workspace idle for two days; never resume or delete it silently. `deliver` plans a whole
goal.

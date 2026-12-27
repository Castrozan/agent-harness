---
name: deep-work
description: Persist task context to disk so big or compaction-prone work survives sessions. Use for 5+ step work or to preserve context.
---

### Workspace

Use it when the user says "big work", the task has more than 5 steps or spans sessions, or they ask to preserve
context; skip quick fixes. Create `.deep-work/{task-slug}/` in the project root and add `.deep-work/` to `.gitignore`.
`prompts.md` holds every user prompt verbatim with timestamps. `plan.md` holds the provisional plan with dependencies
and phase state. `progress.md` records completed work, decisions, rationale and changed files in order. `context.md`
holds requirements, constraints, corrections and findings that cannot be cheaply rediscovered. No raw dumps.

### Update and recover

Write right after a substantial user prompt, after each plan phase and when evidence changes the approach. On session
start or after compaction, read the workspace before continuing and never ask the user to repeat what is persisted. A
fresh agent must be able to recover goal, plan, completed work and discoveries from disk alone.

### Heartbeat

`HEARTBEAT.md` at the worktree root is the active-work signal that `orchestrator heartbeat file --help` describes;
`orchestrator heartbeat check < HEARTBEAT.md` validates it. Its Doing line names the workspace and phase. An
orchestrated session publishes this same file, so keep one heartbeat.

### Cleanup

When work is delivered and confirmed, remove the workspace and clear HEARTBEAT.md. Report workspaces older than 48
hours with no recent progress to the user; never silently resume or delete stale work.

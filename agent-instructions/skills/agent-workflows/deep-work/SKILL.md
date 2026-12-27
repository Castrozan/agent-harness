---
name: deep-work
description: Persist task context to disk so big or compaction-prone work survives sessions. Use for work over 5 steps or when asked to preserve context.
---

### Activation

Use it when the user says "big work", the task has more than 5 discrete steps, the work clearly spans sessions, or the
user asks to preserve context. Skip quick fixes, single-file edits and anything completable in one exchange; when
borderline, take the lighter path unless losing the context would be expensive.

### Workspace

Create `.deep-work/{task-slug}/` in the project root and add `.deep-work/` to `.gitignore` if missing. `prompts.md`
holds every user prompt verbatim with timestamps. `plan.md` holds the current provisional plan with dependencies and
phase state, changed whenever evidence changes the approach. `progress.md` is the chronological record of completed
work, decisions, rationale and changed files. `context.md` holds curated requirements, constraints, corrections and
findings that cannot be cheaply rediscovered. Do not duplicate raw dumps across them.

### Update and recover

Write to disk right after a substantial user prompt, after each plan phase, when evidence changes the approach, and
before replying after significant work. On session start or after compaction, read the workspace before continuing and
never ask the user to repeat what is persisted. Test: a fresh agent must recover the goal, plan, completed work and
material discoveries from disk alone; persist whatever is missing.

### Heartbeat

`HEARTBEAT.md` at the worktree root is the active-work signal that `orchestrator heartbeat file --help` describes;
`orchestrator heartbeat check < HEARTBEAT.md` validates it. Its Doing line names the workspace and current phase. An
orchestrated session publishes this same file as its status, so keep one heartbeat, never a second record.

### Cleanup

When work is delivered and confirmed, remove the workspace directory and clear HEARTBEAT.md. Report workspaces older
than 48 hours with no recent progress entries to the user; never silently resume or delete stale work.

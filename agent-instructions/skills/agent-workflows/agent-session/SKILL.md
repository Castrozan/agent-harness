---
name: agent-session
description: Restart, compact, or exit the current Claude Code, Codex, or OpenCode session from inside it, to apply config or end a finished session.
---

### Target

Run `agent-session` in the foreground through the agent's own shell tool. It takes no target: it controls only the
enclosing pane, found from `HERDR_PANE_ID` in Herdr and otherwise from `REX_BLOCK` in Rex. Outside both it fails.

### Restart

`agent-session restart` makes new configuration live or carries on without waiting for input. Commit pending changes
first: a restart creates a new process and only durable on-disk state survives. Herdr resumes the exact recorded session
in the same pane; Rex resumes it in a replacement pane beside the old one, which then closes. Both refuse before shutdown
when they hold no exact resume record. Expect no reply from the old process: the turn resumes after the restart with the
continuation prompt.

### Compact

`agent-session compact` compacts your own session. Persist the state you must recover first, because only the summary
survives. The command returns at once and compaction starts after the turn ends, so finish the reply and stop. A
continuation prompt then opens a new turn, so never ask the human to resume you. It arrives even when compaction fails,
so it does not prove the context shrank. Clawde-managed sessions may compact.

### Exit

`agent-session exit` only once every task is finished, changes are committed where that applies, and you have
summarized what you accomplished, because that summary is the last thing the human reads. It asks Herdr or Rex to stop
the agent and remove its pane. `agent-session exit --print-target` reports the pane without stopping it.

### Refusals

Restart and exit fail for Clawde-managed sessions, whose wrapper owns the lifecycle. Never work around that boundary
with manual signals or a harness's most-recent-session command.

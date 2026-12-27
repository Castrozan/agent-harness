---
name: orchestrate
description: Drive another agent session, harness or machine over a2a, a pane or ssh. Use when a prompt names a Servant or for parallel peers.
---

### Choosing a peer

A peer is an interactive session in a pane: it shares none of your context, holds one task and answers through scraped
terminal text. Use one for another machine or harness, a session that outlives you, or one already holding the context;
use subagents for read-only breadth and `deliver` to decompose a large goal. When Lucas asks for orchestration, or you
run sub-sessions, read [decisions](references/decisions.md) first: it replaces the drive loop below.

### Launching

Place a same-goal helper as a split of your tab and unrelated work in a new tab. In Rex, run
`rex split -b "$REX_BLOCK" --focus=false -c <dir> --interactive --json -- <harness> <arguments>` and keep the block id.
In herdr, run `herdr pane split --current --direction right --cwd <dir> --no-focus`, then
`herdr agent start <name> --kind <harness> --pane <pane id>`; `agent start` never creates a pane. Without `-b` or
`--current` the split lands on whatever pane the human is looking at. Give each concurrent code-editing peer its own
worktree, or one commits another's changes.

### Reaching

Dispatch with `a2a`, even to your own harness; `a2a list` is the live directory and accepts a pane id, tab label or
Servant name. `ask` blocks until the answer, `send` returns an id for `status`, `cancel` interrupts the turn. Resolve the
peer immediately before each dispatch: labels gain a suffix or move to another session when a second pane claims them.
Two peers can hold one Servant; the refusal lists both. Clawde agents have no Servant.

For another machine run the same `a2a` command there over ssh, quoting the task for both shells, and name only paths or
refs that machine has. Never bind or forward the daemon's port: it is unauthenticated and types into every session.

### Drive loop

Fix the evidence that would settle the goal, then dispatch one self-contained task: goal, constraint, acceptance test,
every path, and a file for any answer longer than a sentence. Keep the task on one line; a newline can submit it half
typed. Inspect the artifact, never the peer's account of it. Correct with one instruction naming the gap, and re-route
the work after two corrections that fail. Finish by telling the peer it is done and closing only panes you launched.

### Traps

A dispatch to a busy peer is typed into its turn, and cancelling one task cancels all riding that turn, so never split a
goal into parallel tasks on one peer. Completion is inferred: a silent turn can return a partial answer after half a
minute, so confirm with a fresh read. Scraped answers lose lists, tables and continuation lines.

A blocked peer waits on a permission or question; answer that in its pane instead of dispatching again. An exited agent
fails as a vanished target. Over ssh, pass your sender identity yourself. A lost `a2a fleet` receipt means uncertain,
never permission to retry.

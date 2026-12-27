---
name: orchestrate
description: Drive another session, Servant or machine over a2a, a pane or ssh.
---

### Choosing a peer

A peer is an interactive session in a pane: it shares none of your context and outlives you. Use one for another harness
or machine, or when it already holds the context; use subagents for read-only breadth. When Lucas asks for
orchestration, or you run sub-sessions, follow [decisions](references/decisions.md) instead of the drive loop.

### Launching

In Rex run `rex split -b "$REX_BLOCK" --focus=false -c <dir> --interactive --json -- <harness> <arguments>` and keep the
block id. In herdr run `herdr pane split --current --direction right --cwd <dir> --no-focus`, then
`herdr agent start <name> --kind <harness> --pane <pane id>`. Without `-b` or `--current` the split lands on whatever
pane the human is looking at. Unrelated work gets a new tab; each concurrent code-editing peer gets its own worktree.

### Reaching

Use `a2a`, even for your own harness: `a2a list` is the live directory, `ask` waits for the answer, `send` returns an id
for `status`. Resolve the peer right before each dispatch, because labels move and two peers can hold one Servant. For
another machine, run `a2a` there over ssh, quoting for both shells, naming only paths it has and stating who you are.
Never bind or forward the daemon's port: it is unauthenticated and types into every session.

### Drive loop

Fix the evidence that would settle the goal, then send one self-contained task on one line: goal, constraint, acceptance
test, every path, and a file for any answer longer than a sentence. Inspect the artifact, never the peer's account of
it. Correct with one instruction naming the gap; after two that fail, re-route. Finish by telling the peer it is done,
and close only panes you launched.

### Traps

A dispatch to a busy peer is typed into its turn, and cancelling one task cancels every task riding that turn. A silent
turn can return a partial answer, so confirm with a fresh read. A blocked peer waits on a permission or a question:
answer in its pane, do not dispatch again. A lost `a2a fleet` receipt means uncertain, never permission to retry.

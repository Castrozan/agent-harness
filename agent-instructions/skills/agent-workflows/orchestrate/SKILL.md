---
name: orchestrate
description: Drive another session, Servant, harness or machine.
---

### Reaching a peer

When Lucas asks for orchestration, or you run sub-sessions, follow [decisions](references/decisions.md) instead of this
page. Use subagents for read-only breadth, a peer for another harness or machine or a context it already holds.

`a2a list` is the live directory, `a2a ask` waits for the answer, `a2a send` returns an id for `status`. Resolve the
peer right before each dispatch, because labels move and two peers can hold one Servant. A dispatch to a busy peer is
typed into its turn, and cancelling one task cancels every task in that turn. For another machine run `a2a` there over
ssh, naming only paths it has and stating who you are. Never expose the daemon's port: it is unauthenticated and types
into every session.

### Launching one

In Rex run `rex split -b "$REX_BLOCK" --focus=false -c <dir> --interactive --json -- <harness> <arguments>`. In herdr
run `herdr pane split --current --direction right --cwd <dir> --no-focus`, then
`herdr agent start <name> --kind <harness> --pane <pane id>`. Without `-b` or `--current` it lands on the pane the human
is looking at. Give each code-editing peer its own worktree.

Send one self-contained task on one line, with every path and a file for any long answer. Judge the artifact, never its
report. When a peer is blocked, answer in its pane. Close only panes you launched.

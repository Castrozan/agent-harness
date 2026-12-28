---
name: orchestrate
description: Launch or orchestrate sessions; use another harness or machine.
---

### Choosing

When Lucas asks you to orchestrate, follow [decisions](references/decisions.md) instead of this page. A session he asks
you to launch is his: brief it, then leave it alone. For your own work use a peer for another harness or machine, or a
context it already holds; otherwise a subagent.

### Launching one

In Rex run `rex split -b "$REX_BLOCK" --focus=false -c <dir> --interactive --json -- <harness> <arguments>`. In herdr
run `herdr pane split --current --direction right --cwd <dir> --no-focus`, then
`herdr agent start <name> --kind <harness> --pane <pane id>`. Without `-b` or `--current` it lands on the pane the human
sees. Give each code-editing peer its own worktree.

Send one self-contained task on one line, with every path and a file for any long answer. Judge the artifact, never the
report. Close only panes you launched.

### Reaching a peer

Resolve the peer with `a2a list` right before each dispatch, because labels move and two peers can hold one Servant. A
dispatch to a busy peer is typed into its turn, and cancelling one task cancels every task in that turn. For another
machine run `a2a` there over ssh, naming only paths it has and stating who you are. Never expose the daemon's port.

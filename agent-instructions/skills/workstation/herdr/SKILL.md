---
name: herdr
description: Operate herdr workspaces, tabs, panes and persistent agent sessions on chise: layout, input, waiting. macOS uses rex.
---

### Orientation

herdr is the multiplexer on chise only; the Macs run Rex (the `rex` skill). Run `herdr <noun> --help` for flags.
Workspaces hold tabs, tabs hold panes, and an agent is a harness process reported against a pane.

Put work unrelated to the current goal in a new tab: `herdr tab create --workspace "$HERDR_WORKSPACE_ID" --cwd <dir>
--no-focus` answers with the root pane id, and `herdr pane run <root pane id> <command>` starts the work there. Keep
work for the current goal in panes of the existing tab. Before delegating part of the goal to another agent or harness,
load `orchestrate`; it owns the same-tab launch and drive loop.

### Agents

`pane run` starts no named agent: name it with `herdr agent rename <pane id> <name>`; until then the pane id is the only
target that resolves. `herdr agent wait <target> --until idle|working|blocked|done|unknown [--timeout MS]` blocks on
reported state (default idle, done or blocked): wait for idle before the first prompt and after every turn instead of
polling `agent read <target> [--source visible|recent|recent-unwrapped|detection] [--lines N]`. A target is the agent
name, a terminal id or a pane id.

`herdr agent prompt <target> <text> [--wait]` submits a prompt. `pane run` appends Enter but is for shell command lines,
not prose. Never send a multi-line prompt as is, since each embedded newline submits mid-thought: write the task to a
file and send a one-line `read <file> and implement it`.

Spawn a herdr agent when the user must watch or steer, or the work needs a persistent session that outlives this
conversation; use the builtin Agent tool for read-only research. Before dispatching concurrent code editors, load the
coding [worktree procedure](../../development/coding/references/worktrees.md) and give each its own worktree, since
non-overlapping file assignments do not isolate the shared Git index. `agent-session restart` resumes the current
conversation in the same pane. A quit harness can leave an idle shell that a later reference focuses as if alive: a pane
is idle when its `foreground_process_group_id` equals its `shell_pid` in `herdr pane process-info`; relaunch into it.

Headless `claude --print` is blocked by a guard; for a genuinely sanctioned one-off, prefix the command with
`CLAUDE_HEADLESS_SANCTIONED=1`.

### Cleanup

Close every pane or tab you create when its work finishes, unless the user asks to keep or take over that session, and
never close a pre-existing one. The close guard needs a literal target id: `herdr workspace|tab|pane close <id>`, never a
bare verb or `$VAR`. A close takes every agent inside with no undo, so re-list and match your own label immediately
before closing. For chords, views, ids and pane-state traps read [knowledge](references/knowledge.md) before typing into
a pane you do not own or steering a view.

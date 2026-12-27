---
name: herdr
description: Operate herdr workspaces, tabs, panes and persistent agent sessions on chise: layout, input, waiting, takeover. macOS uses rex.
---

### Orientation

herdr is the multiplexer on chise only; the Macs run Rex (the `rex` skill). The CLI is self-documenting: run
`herdr <noun> --help` rather than memorizing flags. Workspaces hold tabs, tabs hold panes, and an agent is a harness
process reported against a pane.

Put work unrelated to the current goal in a new tab: `herdr tab create --workspace "$HERDR_WORKSPACE_ID" --cwd <dir>
--no-focus` answers with the tab and its root pane id, and `herdr pane run <root pane id> <command>` starts the work
there. Keep work for the current goal in panes of the existing tab. Before delegating part of the goal to another agent
or harness, load `orchestrate`; it owns the same-tab launch and drive loop.

### Agents

`pane run` starts no named agent: name it afterwards with `herdr agent rename <pane id> <name>`; until then the pane id
is the only target that resolves. `herdr agent wait <target> --until idle|working|blocked|done|unknown [--timeout MS]`
blocks on reported state; without `--until` it matches idle, done or blocked. Wait for idle to cover harness boot before
the first prompt and after every turn instead of polling `agent read`. `herdr agent read <target> [--source
visible|recent|recent-unwrapped|detection] [--lines N]` reads output. A target is the agent name, a terminal id or a
pane id.

`herdr agent prompt <target> <text> [--wait]` submits a prompt. `herdr agent send-keys` and `herdr pane send-keys`
send keys; `pane run` appends Enter but is for shell command lines, not prompt prose. Never send a multi-line prompt
as is, since each embedded newline submits mid-thought: write the task to a file and send a one-line
`read <file> and implement it`.

### When to spawn

Spawn a herdr agent when the user must watch or steer the work, it needs a persistent interactive session, or it must
outlive this conversation. For read-only research, exploration or search use the builtin Agent tool, not herdr. Before
dispatching concurrent code editors, load the coding [worktree procedure](../../development/coding/references/worktrees.md)
and give each its own worktree: non-overlapping file assignments do not isolate the shared Git index.

Restart the current supported session with `agent-session restart`; herdr resumes its exact recorded conversation in
the same pane. Quitting inside a harness can leave an idle shell pane that a later reference focuses as if alive: detect
liveness by process, since a pane is idle when its `foreground_process_group_id` equals its `shell_pid` in
`herdr pane process-info`; relaunch into it.

Headless `claude --print` is blocked by a guard because interactive herdr agents are the sanctioned path; for a
genuinely sanctioned one-off, prefix the command with `CLAUDE_HEADLESS_SANCTIONED=1`.

### Owned pane cleanup

Close every pane or tab you create when its work finishes. Keep it only when the user asks to preserve or take over
that session, and never close a pre-existing pane. A close carries a literal target id or a guard blocks it:
`herdr workspace|tab|pane close <id>` is yours to run, a bare verb or a `$VAR` the guard cannot resolve is not. Ids are
stable and not reused after a close, but a close takes every agent inside with no undo: re-list and match your own label
immediately before closing to prove the target still exists and remains yours.

### Traps

Read [knowledge](references/knowledge.md) before typing any chord into a pane you do not own, before steering a view
from the CLI, or when pane state, reboot resume or the idle gate misbehaves.

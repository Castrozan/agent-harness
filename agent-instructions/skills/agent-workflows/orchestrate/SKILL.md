---
name: orchestrate
description: Delegate same-goal work to another interactive agent, harness, or machine over a2a, a terminal pane, or ssh. Use when a prompt names a Servant, or to spawn parallel peers, dispatch, observe, correct, and repeat.
---

### Core delegation authority

Core [delegation](../../../core-rules/core.md#delegation) owns what the driving agent retains and core
[completion](../../../core-rules/core.md#completion) owns final verification. This skill owns the bounded
peer-transport, dispatch, observation, correction, and settling procedure.

### Orientation

A peer is an interactive agent session sitting in a pane, whatever harness runs it and whatever machine it runs on. It
shares none of your context, holds one task at a time, and answers through scraped terminal text, so orchestration is a
loop of small dispatches and inspections rather than a handoff.

This skill owns peer placement, transport, and that loop; general workspace, tab, and pane mechanics belong to the
skill of the multiplexer you run in: `rex` when `REX_BLOCK` is set, `herdr` when `HERDR_PANE_ID` is. Decomposing a large
goal and writing a long autonomous brief belong to `deliver`. Drive a peer when the work needs another machine, another
harness, a session that outlives you, or a session already holding the context; use your own subagents for read-only
breadth instead.

### Placing a local peer

When delegating part of the current goal on this machine, launch the peer in your own tab. A single same-goal helper
splits your tab; sub-sessions you orchestrate get the workspace [decisions](references/decisions.md) describes, and
unrelated work goes to a new tab.

### Launching a peer in Rex

In Rex, run `rex split -b "$REX_BLOCK" --focus=false -c <dir> --interactive --json -- <harness> <arguments>` and keep
the block id it returns. Without `-b` the split lands on the focused block, which may be one the human switched to.
`--interactive` gives the harness the user's normal shell environment.

### Launching a peer in herdr

In herdr, run `herdr agent start <name> --cwd <dir> --tab "$HERDR_TAB_ID" --no-focus [--split right|down] -- "$SHELL"
-lic 'exec "$@"' herdr-agent-login-shell <harness> <arguments>`. The login-interactive shell restores the user's normal
shell environment before replacing itself with the harness; a direct argv launch inherits the Herdr server's service
PATH and silently drops user commands.

Pin `--tab` and pass `--no-focus`: an unpinned start splits the focused tab, which may be one the human switched to,
while `--workspace` alone does not pin a tab.

### Isolating editing peers

Before launching concurrent code-editing peers, load `coding` and give each peer its own worktree; sharing a checkout
lets one peer commit another's changes.

### Reaching a peer on this machine

One daemon per machine watches the multiplexer and treats every pane running an agent as a peer, declared or ad hoc, so
the reachable set changes as sessions open and close. `a2a list` is that live directory. `a2a ask` submits a task and
blocks until the peer answers. `a2a send` returns a task id to follow with `a2a status`. `a2a cancel` interrupts the
turn without killing the session.

The multiplexer drives the same pane directly and shows what the task view flattens: full scrollback, a permission
prompt, or the keyboard itself. Dispatch with a2a, observe and rescue with the multiplexer. Dispatch to every
interactive peer through a2a, also when it runs your own harness; a harness-native session channel stays for subagents
you spawned, because it neither lists Servants nor crosses harnesses.

### Reaching a peer on another machine

The daemon listens on loopback only, so a remote peer is the same `a2a` command run on the far host over ssh, addressed
by its ssh alias. Quote the task once for your shell and once for the remote one; an unquoted task arrives as separate
arguments and is rejected. Never bind or forward that port onto a shared network: it is unauthenticated and would hand
anyone a keyboard into every live agent session on that machine. Nothing local travels with the task, so name work the
remote peer can actually reach, a path in a repository it has or a ref you pushed, never a scratch path that exists only
here.

### Peer names drift

A peer's address is its tab label, else its working directory's basename, else its pane id, and it silently gains a
pane-id suffix the moment a second pane claims the same name. A cached name can therefore later reach a different
session or none. Re-resolve from `a2a list` immediately before every dispatch rather than reusing a name from earlier in
the task. Renaming the agent or its pane does not change that address; rename the tab when you want a stable one for a
session you spawned.

### Addressing a peer by Servant

Every `a2a` target also accepts a peer's Servant name, in any case, or its harness session id; `a2a list` shows both
beside the peer name. A Servant belongs to the conversation rather than the tab, so a tab rename leaves it intact.

Two live peers can draw the same Servant, and the command then refuses and names every candidate; choose one by peer
name or pane id. Clawde agents carry no Servant, so address them by peer name.

### The drive loop

Drive a helper on your own goal with this loop, one turn at a time: 1) fix the goal and the evidence that would settle
it before dispatching; 2) resolve the peer from the live directory, launching one when none fits, and confirm it is
idle; 3) dispatch one self-contained task naming the goal, the constraints, where to work, and what to report; 4) watch
the turn to its end instead of assuming the first answer is final;

5\) inspect the artifact the turn produced, never the peer's account of it; 6) answer whatever the peer asks, and
correct with one instruction naming the specific gap; 7) repeat from step 3 with the next increment, and re-route the
work when two corrections have not moved it;

8\) close out by telling the peer the goal is met, closing by its literal id every local peer pane you launched and no
other, and removing only what is yours, such as a worktree or a scratch file. Give the peer the smallest increment that
produces inspectable evidence, because a turn you cannot check is a turn you cannot correct.

This loop does not apply to a sub-session you orchestrate; [decisions](references/decisions.md) owns its brief and what
it hears from you.

### Dispatch discipline

The peer discussed nothing with you, so restate the goal, the constraint, the acceptance test, and every path in each
task; a dispatch referring to what you decided earlier reaches an agent with no memory of it. Keep the task itself to
one line and put depth in a file the peer reads, because newline handling differs per harness and a half-submitted
prompt looks exactly like a task in progress.

A dispatch lands in a busy peer's prompt at once and its harness treats it as input typed mid-turn. Every task riding
one turn completes when that turn ends, and cancelling one interrupts the turn and cancels them all, so never split one
goal into parallel tasks against the same peer. Only a composer already holding unsent text refuses the dispatch.

### Completion is inferred not reported

A task completes when the multiplexer reports the peer working and then stopping. A peer with no reported status
completes after roughly half a minute without a new output line, so a long silent turn there hands you a partial answer
while the peer still works. Treat any answer as a signal, then confirm against reported status or a fresh read before
acting on it. When you need a deterministic end, tell the peer to finish its turn with a delimiter line you can
match on.

### Answers are scraped not returned

The answer is pane text filtered to that harness's own marker lines, so continuation lines, lists, and tables are
dropped and a multi-line reply arrives as its first line only. Ask for anything longer than a sentence as a file, a
commit, or a diff and read that yourself; read the pane itself when you need what the task view discarded.

### Decisions travel as cards

When Lucas asks for orchestration or you orchestrate sub-sessions, read [decisions](references/decisions.md) first. It
owns the split between his main session and the orchestrator. It also owns the sub-sessions' workspace, briefs, what you
send them, what Lucas gives you, the event loop, their status from heartbeats, the round view, deciding as Lucas,
releasing a session Lucas takes over, and learning from his corrections. A pane question or a scraped answer arrives
without the context a decision card or a heartbeat carries.

### A2a sender identity

The client labels every message dispatched through a2a with the sender's current Servant name, or its harness session
name when no Servant is assigned. Identity passed over ssh must come from the sending session; the remote machine cannot
infer it.

### When a peer stalls

Blocked means it is waiting on a decision, a permission prompt or a question, so answer that prompt rather than
dispatching again, which a blocked peer refuses. A pane whose agent exited fails the task as a
vanished target, so check liveness before retrying into a dead session. Take the keyboard in its pane when correction
has stopped working, and never leave a stalled peer unattended, because a peer blocked on a prompt burns the goal's time
without reporting anything.

### Fleet registry

`a2a fleet` tracks confirmed hosts, owned panes and durable dispatch intents; read its `--help` and the
[a2a fleet runbook](https://github.com/Castrozan/a2a/blob/main/FLEET.md) before using it. A receipt or ACK is not
completion, and a lost receipt is uncertain, not permission to retry.

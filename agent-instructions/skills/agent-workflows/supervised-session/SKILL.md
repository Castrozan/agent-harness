---
name: supervised-session
description: Run a goal as a supervised dotfiles-session workflow that plans a task board and parallel workers. Use only when the user asks for one, or to steer, answer, inspect or stop a running session.
---

### Opt in

Do every goal in this session by default. A supervised session, where a workflow plans the goal and runs parallel
workers, is the user's opt-in: use one only when they ask for it, for the task or the session they name.

When they opt in, start one at once with `dotfiles-session start --check '<check>' '<goal>'`, taking the whole-project
test or lint command from the project's rules and omitting `--check` when there is none. Read no code, settle no issue
and ask the user nothing first. The workflow discovers the project, plans a task board, asks the owner through the card
and runs parallel workers. Give the goal in the user's words plus only what this conversation already established.

Route a change of direction through `dotfiles-session steer`, a card answer through `dotfiles-session answer` and a halt
through `dotfiles-session stop`, each in the user's words without asking first. Answer a card question yourself when the
user's decisions settle it. Keep one background `dotfiles-session wait` running; act when it returns.

A hook shows the user the session card after every reply and hands it to you with every message, so never repeat it;
say only what you routed or what changed. The card shows each active role's last action and its age.

Run `dotfiles-session inspect` when the card cannot tell you whether the run is doing the right thing: it lists every
step's activity, the board and spend. `inspect <task-id>` shows a task's brief, diff, check output and worker events;
`inspect <step>`, such as `plan` or `work_2`, shows that role's recent tool calls and text. QUIET is normal thinking;
SILENT or STALLED is the signal to stop or steer. Never read Archon's or a harness's private stores to watch a run.

When the card reports the run finished, verify the diff and the final check yourself, repair what the workers left
wrong, then deliver under the project's rules.

The card lists each role's provider, model and effort. `dotfiles-session start --min-tier medium` keeps one run off
small models, and `archon ai tier list` prints the tier to model mapping.

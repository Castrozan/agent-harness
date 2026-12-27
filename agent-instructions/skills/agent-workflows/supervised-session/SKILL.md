---
name: supervised-session
description: Run a goal as a supervised dotfiles-session workflow with a task board and parallel workers; steer, answer, inspect or stop it.
---

### Opt in

Do goals in this session by default. Start a supervised session only when the user asks for one, for the task or
session they name: `dotfiles-session start --check '<check>' '<goal>'`. Pass the project's whole-project test or lint
command as the check and omit `--check` when there is none. Do not read code or settle issues first; the workflow
discovers the project and asks the owner through the card. Give the goal in the user's words plus only what this
conversation already established.

### Drive it

Relay a change of direction with `dotfiles-session steer`, a card answer with `dotfiles-session answer` and a halt
with `dotfiles-session stop`, each in the user's words without asking first. Answer a card question yourself when the
user's decisions settle it. Keep one background `dotfiles-session wait` running and act when it returns. A hook shows
the user the card after every reply, so never repeat it; say only what you routed or changed.

### Inspect

Run `dotfiles-session inspect` when the card cannot tell you whether the run is doing the right thing, then `inspect
<task-id>` or `inspect <step>` such as `plan` or `work_2`. QUIET is normal thinking; SILENT or STALLED means stop or
steer. Never read Archon's or a harness's private stores to watch a run.

### Finish

When the card reports the run finished, verify the diff and the final check yourself, repair what the workers left
wrong, then deliver under the project's rules. `--min-tier medium` keeps one run off small models.

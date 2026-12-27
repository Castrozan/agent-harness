---
description: Agent behavior instructions specific to the .dotfiles repository
alwaysApply: true
---

### Live checkout

Scripts, skills, instructions and app configuration run straight from this checkout: a saved edit reaches every running
agent at once, so leave each file working at every save. Nix installs only packages, interpreters, services, secrets and
system settings. Changes made outside the checkout are drift; edit the owning file here.

Load the `nix` skill for the repo map and placement rules, `agent-harness` for harness behavior. Codex discovers neither
and reads their `SKILL.md` under `agent-harness/agent-instructions/skills/`.

### Commit and push

A hook formats and commits every file edit alone, in the repository or submodule that owns it. Commit by hand only when
the edit says its commit was skipped or a shell command changed files; make that your very next call. Hand back a path
someone else changed with `: not-mine PATH`. Commit submodule pins, then push, before ending your turn.

Work on the shared checkout's `main`. When it differs from `origin/main`, rebase and resolve conflicts yourself, in the
checkout if its tree is clean, otherwise in a worktree; then fast-forward the checkout. Never autostash, reset or
force-push there, and never leave pushing to the steward or the user. An edit you cannot find is usually in a sibling
worktree.

### Configuration

Put content in a plain file linked or run through `pkgs.liveCheckoutPath`, never `.text`, `readFile` or a bare store
path, except for what root runs, a build reads, or must work while the checkout is broken. Support every system type,
guarding with `isNixOS`/`isDarwin`. Reach Claude Code, Codex and OpenCode together, then Pi.

Set up agenix secrets without asking: encrypt, register, deploy. Clear state left by removed configuration with a one-off
command on each machine, never with committed cleanup code.

Scripts are Python 3.12 run by Nix, without uv, venv or pip; bash only for thin wrappers. More than ten lines of logic
goes in the module's `scripts/` directory. Fix a problem at its source before adding a daemon, unit or timer.

### Before touching

Read `$XDG_DATA_HOME/nvim/KEYMAPS_POLICY.md` before any Neovim keybind, `agent-harness/harnesses/clawde/knowledge.md`
before agent, supervisor or heartbeat behavior, and the `agent-harness` workflows reference before a workflow. Run model
evaluations only when asked.

### Refused commands

`fleet-kernel` judges the programs a command would start. A wrong refusal is a missing example in
`machine-configuration/development/fleet-kernel/kernel/command/`, not something to phrase around. When Lucas asked for
exactly this, pass his real words the way the refusal shows; never invent them.

### Rebuild

Run `rebuild` only when a Nix file, lock file, package, service, secret or newly linked file changed; sudo never prompts.
Leave remote rebuilds to stewards unless the task needs them. On NixOS it stashes tracked changes idle over a minute;
look for vanished edits in the stash list.

Only chise runs herdr, one server hosting the whole fleet. Restarting or updating that server needs Lucas's explicit
approval; a full restart drops every session, so then stop it detached, after your final report.

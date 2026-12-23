---
description: Agent behavior instructions specific to the .dotfiles repository
alwaysApply: true
---

### Orientation

This repository is the declarative source of truth for every configured machine. Nix modules produce all packages,
services, host and user settings, dotfiles, secrets, packaged scripts and agent instructions; rebuilds materialize them.

Hand changes on the running machine are drift that rebuilds erase. Edit the owning module. Before guessing where
something lives, load the `nix` skill for the repo map, host split, secrets, script packaging and placement rules.
`knowledge-search` finds documented knowledge in this checkout's markdown by meaning, where grep needs exact wording.

### Repo local skills

`nix` and `agent-harness` describe this repo and deploy only into its ignored project skill directories. Claude and
OpenCode discover them here. Codex discovers only home skills, so read
`agent-harness/agent-instructions/skills/services/nix/SKILL.md` and
`agent-harness/agent-instructions/skills/agent-workflows/agent-harness/SKILL.md` directly. Optional knowledge chapters
live at `references/knowledge.md` beneath each skill.

### Stewardship

This repo is kept synced, green, and pushed by a per-machine steward: a deterministic maintenance cycle that wakes a
model only on a failure it cannot resolve. It keeps idle machines current and waits rather than rebase a checkout under
active work, so the session doing that work consolidates its own history.

Committing straight on the shared checkout's `main` is the usual path. When `main` and `origin/main` differ, rebase your
commits onto `origin/main` and resolve conflicts yourself, submodule gitlinks included. Re-run the checks your change
requires and push fast-forward only; never leave this to the steward or report it as pending on the human.

Rebase in the shared checkout when its tree is clean, otherwise in your own worktree or a detached checkout. Never
autostash, reset, or force-push there: each moves a peer's uncommitted or unpushed work. Once pushed, fast-forward the
shared checkout's `main` if it is behind.

Treat CI failures on `main` during active WIP as expected. Check ongoing work and its context before escalating; do not
alert or initiate unsolicited repairs solely because `main` is red while that work is in progress. Existing validation
requirements for changes you own still apply.

### Configuration

Every configuration change lives in this repo and applies declaratively through its capabilities - nix modules,
home-manager, agenix, overlays, packaged scripts - never by mutating a machine by hand outside the repo. Fold new config
into the existing module structure rather than adding one-off files. Make it work on every system type this repo targets
(NixOS and darwin) when the feature allows, guarding platform-specific pieces behind `isNixOS`/`isDarwin`. Across the
harnesses this repo drives, reach Claude Code, Codex and OpenCode together, then Pi where it supports the capability.

Lucas always authorizes setting up agenix files: obtain the secret value, encrypt the `.age` file, register it in the
secret sources, and deploy it without asking.

Clear state left behind by removed configuration with a one-off command or script on each affected machine, then verify
it is gone. Never commit cleanup code that runs once and then stays as dead code. This cleanup is the one exception to
never mutating a machine by hand.

### Nvim keymaps

Read `$XDG_DATA_HOME/nvim/KEYMAPS_POLICY.md` before suggesting, adding, or restoring a Neovim keybind.
The [Neovim repository](https://github.com/Castrozan/neovim/blob/main/KEYMAPS_POLICY.md) owns the policy.

### Scripts

Python 3.12 is the default language for scripts. Use bash only for a thin wrapper gluing shell-native tools where
Python would just be `subprocess.run` calls. Python scripts run via Nix: no uv, no venv, no pip. Only scripts under 10
lines of logic may live inline in `.nix` files; anything longer goes to a file under the module's `scripts/` directory,
referenced by path.

### Performance

Measure the changed path and set a bound on its responsiveness, memory, CPU, process count, and network activity. Fix a
problem at its source before adding a systemd unit, timer, daemon, or any other always-running system.

### Testing

Use the smallest checks that verify the change; a formatting-only edit needs none. Build or evaluate Nix only via
`rebuild`; CI covers what it skips. Require CI only for affected integrations or platforms local checks cannot verify.

Test every Neovim change live in a new terminal pane; automated and headless checks do not replace this manual test.

Before adding or keeping a test or an eval case, read what earns one in `repository/verification/TESTING.md`.

### Change review scope

Before pushing a substantive change, load the `review` skill and follow its dotfiles-change procedure over the exact
commits you added; when the harness cannot load skills, read
`agent-harness/agent-instructions/skills/development/review/SKILL.md` and its `references/dotfiles-change.md` chapter
instead. Commit first: this checkout is shared, so a review of the working tree reads whatever peers left uncommitted,
and a confirmed finding belongs in a follow-up commit rather than an amend a peer may already have built on.

A change is substantive when a wrong edit would survive formatting and still change machine or agent behavior, a build,
a deployment, or a dependency. The same holds for a wrong edit to an interface, a test, security, a secret, what this
public repository exposes, or an operational instruction. A change is also substantive when correctness depends on
several files changing together.

Skip the review only when every hunk is demonstrably non-semantic. That means a formatting or prose correction that
alters no command, path, identifier, factual claim, policy or behavior. Review the whole change when substantive and
non-substantive hunks are mixed or the classification stays uncertain. Changed line and file counts never decide this,
and skipping review does not waive verification required by [testing](#testing).

### Workflows

Keep every dotfiles workflow inside the call budget of the `agent-harness` workflows reference. Author further dotfiles
workflows as Archon YAML definitions under `agent-harness/workflows/definitions/`, or under the owning skill's
`workflow/` directory, rather than ad-hoc subagent fan-out. Register each one and its matching `dotfiles-*` command in
`agent-harness/workflows/workflows-home-manager.nix`; that command runs it through Archon on the calling harness.

### Workflow

Every file edit commits itself: a hook formats the file and commits it alone, in the repository or submodule that owns
it, before the edit call returns. Never follow an edit with your own `git add` or `git commit`.

Commit by hand only when the edit reports that its commit was skipped, or when a shell command changed the file, since
the hook sees only edit tools. Make that commit your very next call; a hook denies other work until a skipped edit is
committed.

Once every edit is committed, in this order: 1) review substantive commits per
[change review scope](#change-review-scope); 2) run the verification [testing](#testing) requires; 3) push; 4) when CI
is required, watch every run for the full SHA in the background and accept only terminal success. A CI run reports all
its failures, so fix the whole batch before pushing again.

### Worktrees

This checkout keeps many sibling worktrees live at once. Search them before declaring an expected edit missing, because
an edit you cannot find here is usually sitting in another checkout rather than lost.

### Applying clawde agent changes

Every fleet trap that leaves no trace in the source - wrapper respawn, resume identity, supervisor reconciliation,
channel gating, the steward loop, the shared server cgroup - is in `agent-harness/harnesses/clawde/knowledge.md`; read
it before touching any agent, supervisor or heartbeat behavior.

### Agent instructions

Required CI runs `agent-evals check --gravado` without model credentials; it does not prove current model behavior.
`dotfiles-evals` is `agent-evals` with this repository's config, and `dotfiles-evals check` gives the strict verdict.

Do not proactively run `dotfiles-evals baseline --rodar` after instruction edits: the full model suite is slow and
routing evals flake, so re-recording can commit transient failures. Measure only on an explicit request, a diagnosed
quality regression or a deliberate instruction improvement.

### Herdr server restart

Only chise runs herdr; the Macs run Rex. On chise, herdr is one shared server, the `default` session, hosting the whole
clawde fleet, the steward, and the interactive session at once. Rebuild must preserve attached clients and running pane
processes; installing a new package does not mean the running server has changed.

Activating a server update requires the user's explicit approval, current or prior: live handoff preserves pane
processes but disconnects clients, while a full `herdr server stop` and relaunch restarts every session and drops the
whole fleet. Keep server activation separate from ordinary rebuilds. When a full restart is approved, stop the server
detached after a short delay so the final report flushes before this session drops.

### The build cannot see untracked files

`rebuild` builds from `git+file://` with submodules: a dirty tree copies modified tracked files into the store but
silently excludes untracked ones, so a new file never staged is missing while its tracked callers are present. The
auto-stage helper rescues only `.nix`; every new `.swift`, `.py`, `.lua` and `.js` is exposed. Stage each new file by
name before rebuilding. "rebuild complete" does not prove a compiled artifact shipped: check the binary's mtime or
source hash and the compile step's own output.

### Submodule gitlinks

The build resolves a submodule at the gitlink recorded in the superproject, not at its working-tree HEAD, so a commit
inside the submodule is invisible until the bumped gitlink is committed in the superproject.

The submodule is often parked on a detached HEAD carrying another agent's unpushed commits. Committing there strands
your work on a branchless stack that a reset orphans, and staging the submodule path captures the live HEAD, dragging
their unpushed work into your commit. Stage the intended pointer with `git update-index --cacheinfo` instead.

### Machine-local wrapper and chise extension

On a host with a machine-local entrypoint, `rebuild` resolves that whole repository through the local Git fetcher and
disables lock writes, keeping relative imports in one flake source. Never copy only `flake.nix` into `/etc/nixos` or add
the wrapper as its own input. The Git source excludes untracked files, so stage every new wrapper file; if a wrapper
change does not appear, inspect the deployed runtime rather than its ignored lock file.

On chise, `~/zanoni-system` is a private flake layering chise-only configuration and secrets onto this repo; `rebuild`
and the chise steward build it when its `flake.nix` exists, and chise must also build without it. Check it before
declaring a live chise service, unit, secret or option undeclared. It is a standalone repo with its own origin: commit
extension changes there, and never make public configuration depend on it.

### Activation traps

A `Type=oneshot` unit that runs for minutes or polls a condition freezes the whole rebuild, because activation waits for
its `ExecStart` whenever `restartTriggers` or a changed definition marks it for restart. Nothing reports an error and
killing it leaves activation half applied. For a timer-driven oneshot set `restartIfChanged = false` and
`stopIfChanged = false` and drop the secret restart trigger. `RuntimeMaxSec` is ignored on oneshots; `TimeoutStartSec`
is the ceiling.

A failing activation can report green. `rebuild` sets the system profile, then activates through the deploy-rs
activator, and a non-zero exit rolls the profile back and fails the rebuild. An unguarded step that exits non-zero
instead leaves `current-system` frozen on an old generation while later rebuilds look like no-ops, because a failing
pipe under strict mode kills the wrapper before its own diagnostics print. When changes stop deploying for no visible
reason, check the `current-system` mtime, then rerun capturing both streams and the real exit code.

### Darwin traps

Home Manager's `copyApps` modifies application bundles and needs App Management permission from the responsible
process; its failed check resets that privacy service, discarding existing grants. `linkApps` replaces a directory
symlink without touching bundles or grants, and the shared Darwin configuration selects it. A rebuild still reporting
`checkAppManagementPermission` is activating a generation with app copying enabled: inspect that generation and module
before asking for another privacy grant.

An ad-hoc-signed nix binary has a code hash tied to on-disk content, so replacing or collecting a store path under a
running process makes the kernel invalidate the mapped image and kill it. A rebuild that changes a terminal
multiplexer's store hash kills the running server and all sessions even when the version is unchanged, with no kill
command in any history. Confirm with the system log (search for the signature-issue message near the death window). The
remedy is session restore; the kill cannot be prevented.

After a rebuild that rewrites a declared launch agent's plist, the agent can vanish from `launchctl` entirely: neither
disabled nor erroring, no log line, no failed step. When an agent's output looks stale after a rebuild, list it in
`launchctl` first. Re-registering needs an enable before the bootstrap, since a bare bootstrap on a disabled label fails
with an opaque IO error. Agents built with `mkRebuildSafeLaunchAgent` keep their plist stable, and
`restartWhenPackageChanges` restarts one in place and loads it again if absent; the rest drift silently.

On darwin the session path is `/run/current-system/sw/bin`, the default nix profile, `/usr/bin`, `/bin`, all ahead of
`/etc/profiles/per-user/<user>/bin`. A home-manager package whose command also exists in macOS (git, curl, tar, jq, vim,
python3) therefore never wins, and nothing visible says so. Do not hoist the home profile above `/usr/bin`: it carries
a gcc wrapper as `cc`, cctools as `ld` and `as`, and llvm as `ar`, which would swap every native build's toolchain.
Put a command that must beat a macOS binary in `environment.systemPackages`.

### Agenix

The home-manager agenix activation agent can loop on a stale read-only temporary file it recreates and cannot
overwrite, dying on that secret before reaching any later one. A newly added secret then does not decrypt machine-wide
while older ones from a previous generation stay present. The activation log names the blocking secret. Clear the
temporary file or the whole generation directory, kickstart the agent, and verify by decrypting the secret directly.

`secrets/secrets.nix` names one ssh key per machine, and each is that machine's `~/.ssh/id_ed25519.pub`, not
`/etc/ssh/ssh_host_ed25519_key.pub`. Decrypt by hand with `age --decrypt --identity ~/.ssh/id_ed25519`, no sudo. Using
the host key fails with "no identity matched any of the recipients", which reads like a wrong recipient set or a corrupt
file. Armored files defeat grep sanity checks too: recipient stanzas sit inside the base64 body, so grepping for
`ssh-ed25519` finds nothing in a good secret. Decode the body first, then count `-> ssh-ed25519`.

### Neovim

Home Manager links `~/.config/nvim` to the pinned Neovim flake; LazyVim settings, plugin lockfile and spell directory
stay writable under `$XDG_STATE_HOME/nvim/configuration`. After rebuilding, resolve `~/.config/nvim` to check the active
target, and verify keys in a new terminal pane. Resolve `git config core.hooksPath` before editing a git hook: a local
override can leave the repo running no hook at all.

### Tests and reports

The python test tier is provisioned on every machine and fails loudly when a runner is absent, so a skip is a real
signal. The quick and nix tiers run only the unit scope, so integration and end-to-end tests slip past them; CI is the
gate. Reports are published to a single bucket prefix by exactly one workflow; a second publisher clobbers the output.

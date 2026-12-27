### Untracked files and submodules

`rebuild` builds from `git+file://` with submodules: modified tracked files reach the store but untracked ones are
silently excluded, so a new file never staged is missing while its tracked callers are present. The auto-stage helper
rescues only `.nix`; every new `.swift`, `.py`, `.lua` and `.js` is exposed. Stage each by name. "rebuild complete" does
not prove a compiled artifact shipped: check the binary's mtime or source hash and the compile output.

A submodule resolves at the gitlink recorded in the superproject, not at its HEAD, so a commit inside it is invisible
until the bumped gitlink is committed. The submodule is often parked on a detached HEAD carrying another agent's
unpushed commits; staging its path would drag that work into your commit and a reset would orphan yours. Stage the
intended pointer with `git update-index --cacheinfo`.

### Wrapper and chise extension

On a host with a machine-local entrypoint, `rebuild` resolves that whole repository through the local Git fetcher with
lock writes disabled. Never copy only `flake.nix` into `/etc/nixos` or add the wrapper as its own input. Stage every new
wrapper file; if a change does not appear, inspect the deployed runtime, not the ignored lock file.

On chise, `~/zanoni-system` is a private flake layering chise-only configuration and secrets onto this repo; `rebuild`
and the steward build it when its `flake.nix` exists, and chise must also build without it. Check it before declaring a
chise service, unit, secret or option undeclared. It is its own repo with its own origin: commit changes there, and never
make public configuration depend on it.

### Activation traps

Activation waits for a restarted `Type=oneshot` unit's `ExecStart` to finish, so a oneshot that runs for minutes or
polls freezes the whole rebuild silently, whenever `restartTriggers` or a changed definition marks it for restart. For a
timer-driven oneshot set `restartIfChanged = false` and `stopIfChanged = false` and drop the secret restart trigger.
`RuntimeMaxSec` is ignored on oneshots; `TimeoutStartSec` is the ceiling.

An unguarded activation step that exits non-zero can leave `current-system` frozen on an old generation while later
rebuilds look like no-ops, because a failing pipe under strict mode kills the wrapper before its diagnostics print. When
changes stop deploying for no visible reason, check the `current-system` mtime, then rerun capturing both streams and the
real exit code.

### Darwin traps

Home Manager's `copyApps` needs App Management permission and its failed check resets that privacy service, discarding
existing grants; `linkApps` does not, and the shared Darwin configuration selects it. A rebuild still reporting
`checkAppManagementPermission` is activating a generation with app copying enabled: inspect it before asking for another
grant.

Replacing a store path under a running ad-hoc-signed nix binary makes the kernel kill it. A rebuild that changes a
terminal multiplexer's store hash kills its server and every session even with an unchanged version, with no kill
command in any history (confirm with the system log's signature-issue message). The remedy is session restore.

A rebuild that rewrites a declared launch agent's plist can leave it absent from `launchctl`, neither disabled nor
erroring, with no log line. When an agent looks stale after a rebuild, list it in `launchctl` first; re-registering needs
an enable before the bootstrap. Agents built with `mkRebuildSafeLaunchAgent` keep their plist stable and
`restartWhenPackageChanges` restarts them in place; the rest drift silently.

The darwin session path puts `/run/current-system/sw/bin`, the default nix profile, `/usr/bin` and `/bin` ahead of
`/etc/profiles/per-user/<user>/bin`, so a home-manager package named like a macOS binary (git, curl, tar, jq, vim,
python3) never wins. Do not hoist the home profile: it carries `cc`, `ld`, `as` and `ar` wrappers that would swap every
native build's toolchain. Put a command that must beat a macOS binary in `environment.systemPackages`.

### Agenix

The home-manager agenix activation agent can loop on a stale read-only temporary file it cannot overwrite, dying on that
secret before reaching later ones: a newly added secret then does not decrypt machine-wide while older ones look
healthy. The activation log names the blocker. Clear the temporary file or generation directory, kickstart the agent,
and verify by decrypting the secret directly.

Recipients in `secrets/secrets.nix` are each machine's `~/.ssh/id_ed25519.pub`, not the ssh host key. Decrypt by hand with
`age --decrypt --identity ~/.ssh/id_ed25519`, no sudo; the host key fails with "no identity matched any of the
recipients", which reads like a wrong recipient set. Recipient stanzas sit inside the base64 body, so grepping the file
for `ssh-ed25519` finds nothing in a good secret: decode first, then count `-> ssh-ed25519`.

### Neovim

`~/.config/nvim` links to the pinned Neovim flake; LazyVim settings, lockfile and spell directory stay writable under
`$XDG_STATE_HOME/nvim/configuration`. After rebuilding, resolve `~/.config/nvim` to check the active target.

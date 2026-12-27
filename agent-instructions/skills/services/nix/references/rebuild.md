### Running it

Rebuild only for a changed Nix file, lock file, package, service, secret or newly linked file. Commit first: untracked
files are silently left out, and a submodule builds at its committed gitlink. Run `rebuild`, then `rebuild wait` in the
background; `rebuild log` has the output. A second `rebuild` replaces the running one, so never cancel a peer's. Fix or
revert the commit of yours that broke it; tell a peer about theirs. On NixOS it stashes tracked changes idle over a
minute: look there for vanished edits.

### When it did not land

Check the running artifact. If the store path never changes, delete `~/.cache/nix/fetcher-cache-v*.sqlite`; no flag
clears that cache. If `current-system` keeps an old mtime, an activation step failed silently: rerun it capturing both
streams.

chise builds through `~/zanoni-system`, a private wrapper flake: read it before calling a chise service, secret or
option undeclared. Activation waits for a restarted `Type=oneshot`, so a timer-driven one needs
`restartIfChanged = false` and `stopIfChanged = false`.

On a Mac, a new multiplexer store hash kills its server and every session. launchd can drop a rewritten agent without an
error: check `launchctl`, and build agents with `mkRebuildSafeLaunchAgent`. `/usr/bin` precedes the user profile, so a
command that must beat a macOS one goes in `environment.systemPackages`.

When a new secret does not decrypt but older ones do, the agenix agent is looping on a stale temporary file its log
names: remove it and kickstart the agent. Recipients are each machine's `~/.ssh/id_ed25519.pub`, not the host key.

### Slow rebuilds

Phase seconds are in `~/.local/state/dotfiles/rebuild-memory/history.jsonl`. A long prefetch means a pinned commit is
missing locally. A package whose `src` filters a flake input copies that input on every commit: override `src` with the
input itself. Every `home.activation` step runs each time, so guard a new one with `pkgs.runWhenChanged`.

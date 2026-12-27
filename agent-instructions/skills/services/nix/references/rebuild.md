### When to rebuild

Rebuild only for a changed Nix file, lock file, package, service or secret, or to link a newly added file. Edits to
files already linked or run through `pkgs.liveCheckoutPath` are live on save. Say "I'm using the nix skill's rebuild
capability to apply configuration changes." before running it.

Nix reads the git index, not the working tree: stage each new file by name before rebuilding, never `git add -A` or
`git add .`, since parallel work shares the index. Edits already commit themselves through the hook.

### Running

`rebuild` detects the platform (`darwin`, `nixos` or `home-manager`) and sources `nix-daemon.sh` when `nix` is missing.
It starts in the background and returns at once; its exit status only says it started. Use `rebuild wait` for the
verdict (it exits with the build's status), `rebuild status`, `rebuild log [--follow]` and `rebuild cancel`.
`rebuild --foreground` is start plus wait. `rebuild boot` stages a boot generation on NixOS only. `--measure-memory`
records memory metrics. It also runs `git submodule update --init --recursive --merge` first, leaving diverged
submodules as they are, so the build uses their pinned commits.

Builds from source (forks, custom packages) can exceed 10 minutes. Run `rebuild wait` in the background, read
`rebuild log` once it returns, and never poll with a timeout above 60000ms: one long poll eats the agent's timeout
budget and bricks the session. Do not pipe through `tail` in the background; it buffers everything.

### Contention

There is no queue. A new `rebuild` while another is building stops that build and starts one from the current checkout,
which holds everyone's work. Never stopped: an activation, and a build whose oldest unserved requester has already
waited 20 seconds. Commit, run `rebuild`, then `rebuild wait`: it ends with the first finished build containing your
request and says whether your change is active. Never cancel a peer's build. Every rebuild builds the shared `main`, so
rebuild yourself only when you need the result live to verify your own work.

The `prepare-commit-msg` hook stamps each agent commit with an `Agent-Name` trailer; never write it by hand. The agent
whose commit broke a build repairs it before anything else: either a quick fix needing no full rebuild (fix forward and
push) or, when the fix needs its own full rebuild, `git revert` your commit, push, and redo the change off `main`. Never
repair or revert a peer's commit; message its author over `a2a`. Tell the lock holder when you push behind its running
rebuild, tell peers when your commit broke a build or you reverted it, and `a2a send` the author of a failing commit
the log path.

### Platforms

NixOS rebuilds the full system (services, kernel, boot) with home-manager as a module. Standalone home-manager covers
user packages, dotfiles and user services only, and takes no exclusive lock.

### Stale fetcher cache

`rebuild` resolves the flake through the git fetcher (`?submodules=1`), whose cache in
`~/.cache/nix/fetcher-cache-v*.sqlite` can pin an old repo revision. Symptom: `rebuild` exits 0 but the change is not
live and the built store path never changes. Confirm by comparing `builtins.getFlake`'s `.rev` to
`git rev-parse HEAD`. `--refresh`, `--option eval-cache false` and `--option tarball-ttl 0` do not clear it. Fix:
`rm -f ~/.cache/nix/fetcher-cache-v*.sqlite`, then rebuild; delete only that file, not all of `~/.cache/nix`.

Verify a deploy from the installed artifact, not the exit code. The hyprland python scripts are `writeShellScriptBin`
wrappers that `exec` a separate `<hash>-source.py`; grep that file, since the wrapper itself lacks your change.

### Troubleshooting

An import error means a file is not staged. Attribute not found means a module is not imported in `home.nix` or
`configuration.nix`. Unfree packages: rebuild sets `NIXPKGS_ALLOW_UNFREE=1`. Wrong config: the session context's User
field must match the flake configuration name.

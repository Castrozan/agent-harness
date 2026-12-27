### When and how

Rebuild only for a changed Nix file, lock file, package, service or secret, or to link a newly added file; edits to
files already linked or run through `pkgs.liveCheckoutPath` are live on save. Nix reads the git index: stage each new
file by name before rebuilding, never `git add -A` or `git add .`, since parallel work shares the index.

`rebuild`
detects the platform, sources `nix-daemon.sh` when `nix` is missing, starts in the background and returns at
once; its exit status only says it started. `rebuild wait` blocks and exits with the build's status, `rebuild status`,
`rebuild log [--follow]` and `rebuild cancel` do what they say, and `--foreground` is start plus wait. `rebuild boot`
stages a boot generation on NixOS only. First it runs `git submodule update --init --recursive --merge`, leaving
diverged submodules alone, so the build uses their pinned commits.

Builds from source can exceed 10 minutes: run `rebuild wait` in the background, read `rebuild log` once it returns, and
never poll with a timeout above 60000ms, which eats the agent's timeout budget and bricks the session. Never pipe the
background build through `tail`; it buffers everything.

### Contention

There is no queue. A `rebuild` while another is building stops that build and starts one from the current checkout,
which holds everyone's work. Never stopped: an activation, and a build whose oldest unserved requester has already
waited 20 seconds. Commit, run `rebuild`, then `rebuild wait`: it ends with the first finished build containing your
request and says whether your change is active. Never cancel a peer's build. Every rebuild builds the shared `main`, so
rebuild only when you need the result live to verify your own work. Standalone home-manager takes no exclusive lock.

The `prepare-commit-msg` hook stamps each agent commit with an `Agent-Name` trailer; never write it by hand. The agent
whose commit broke a build repairs it first: fix forward and push when the fix needs no full rebuild, otherwise
`git revert` your commit, push, and redo the change off `main`. Never repair or revert a peer's commit; `a2a send` its
author the log path. Tell the lock holder over `a2a` when you push behind its running rebuild, and tell peers when your
commit broke a build or you reverted it.

### Stale fetcher cache

The git fetcher (`?submodules=1`) caches the repo revision in `~/.cache/nix/fetcher-cache-v*.sqlite` and can pin an old
commit. Symptom: `rebuild` exits 0 but the change is not live and the built store path never changes; confirm by
comparing `builtins.getFlake`'s `.rev` to `git rev-parse HEAD`. `--refresh`, `--option eval-cache false` and
`--option tarball-ttl 0` do not clear it. Fix: `rm -f ~/.cache/nix/fetcher-cache-v*.sqlite` and rebuild; delete only
those files, not all of `~/.cache/nix`.

Verify a deploy from the installed artifact, not the exit code. The hyprland python scripts are `writeShellScriptBin`
wrappers that `exec` a separate `<hash>-source.py`: grep that file, since the wrapper lacks your change.

### Slow rebuilds

Each phase's seconds are in `~/.local/state/dotfiles/rebuild-memory/history.jsonl`. Submodules are fetched from this
checkout, so a long prefetch means a pinned commit is missing locally. A package whose `src` filters a flake input
copies that whole input again on every commit: override `src` with the input itself. Every `home.activation` step runs
on every activation, so guard a new one with `pkgs.runWhenChanged` and never start one process per file.

macOS throttles whatever Rex starts, so on Darwin Home Manager activation runs through a launchd service without Rex's
privacy grants. A step that scripts another app or edits an app bundle would hang on a permission dialog there: call it
from `backend_after_switch` instead.

### Troubleshooting

An import error means a file is not staged; attribute not found means a module is not imported in `home.nix` or
`configuration.nix`. Rebuild sets `NIXPKGS_ALLOW_UNFREE=1`.

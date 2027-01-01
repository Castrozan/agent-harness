---
name: nix
description: This repo's Nix, file placement, secrets, rebuild, containers.
---

### Placement

A module lives in `machine-configuration/<domain>/<capability>/` with its config and `scripts/`; the Nix file's suffix
`-nixos`, `-nix-darwin` or `-home-manager` names how it deploys. Machines live in
`machine-configuration/machines/<alias>/`, where `home.nix` only imports; private values in `private-configuration/`,
which mirrors the domains. A new host is one more factory call in `repository/flake-assembly/outputs.nix`, never a list
or a scan. Take `isNixOS` and `isDarwin` as arguments and guard with `lib.mkIf`. A harness change reaches Claude Code,
Codex and OpenCode together, then Pi. Read `tools/neovim/KEYMAPS_POLICY.md` before any Neovim keybind.

### Live files

Link config with `config.lib.file.mkOutOfStoreSymlink (pkgs.liveCheckoutPath ./file)`, a whole directory when files will
be added, and wrap a script as `exec ${python}/bin/python3 ${pkgs.liveCheckoutPath ./scripts/name.py} "$@"`. Use
`.text`, `readFile` or a bare store path only for what root runs, a build reads, or must work while the checkout is
broken. Scripts are Python 3.12 without uv, venv or pip. Fix a problem at its source before adding a daemon, unit or
timer.

### Inputs and secrets

Bump an input Lucas owns, forks, changed or uses from Blood to its latest commit without asking, once it is in use; move
any other input only when asked. Bump one at a time with `nix flake update dependencies/<name>`; a bare name moves all.
Script tools are submodules under `tools/`: push inside the tool, then commit the gitlink. Set up agenix without asking:
encrypt under `secrets/`, register in `secrets/secrets.nix`, guard the consumer with `pathExists`, deploy. Clear state
left by removed configuration with a one-off command per machine, never committed code.

Use `scripts/docker-manager --help`, never raw `docker` or `podman`. Read [rebuild](references/rebuild.md) before
running `rebuild`, or when a change did not land.

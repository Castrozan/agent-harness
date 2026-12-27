---
name: nix
description: Edit this repo's Nix, place files, secrets, rebuild, containers.
---

### Placement

A module lives in `machine-configuration/<domain>/<capability>/` with its config and `scripts/`; the suffix `-nixos`,
`-nix-darwin` or `-home-manager` names how it deploys. Machines live in `machine-configuration/machines/<alias>/`, where
`home.nix` only imports. Private values go in `private-configuration/`, which mirrors these domains. A new host is one
more factory call in `repository/flake-assembly/outputs.nix`, never a list or a scan.

Support every system: take `isNixOS` and `isDarwin` as arguments and guard with `lib.mkIf`, because
`builtins.pathExists /etc/NIXOS` breaks pure evaluation. A harness change reaches Claude Code, Codex and OpenCode
together, then Pi.

### Live files

Nix installs packages, interpreters, services, secrets and system settings; the rest runs from the checkout. Link config
with `config.lib.file.mkOutOfStoreSymlink (pkgs.liveCheckoutPath ./file)`, a whole directory when files will be added.
Wrap a script as `exec ${python}/bin/python3 ${pkgs.liveCheckoutPath ./scripts/name.py} "$@"`. Avoid `.text`, `readFile`
and bare store paths, except for what root runs, a build reads, or must work while the checkout is broken.

Scripts are Python 3.12 run by Nix, without uv, venv or pip; bash only wraps, and logic past ten lines goes in
`scripts/`. Fix a problem at its source before adding a daemon, unit or timer.

### Inputs, tools and secrets

Inputs live in `repository/flake-assembly/dependencies/flake.nix`. Bump one only when asked, with
`nix flake update dependencies/<name>`; a bare name only warns. Tools made of scripts are submodules under `tools/`: push
inside, then commit the gitlink.

Set up agenix without asking: encrypt under `secrets/`, register in `secrets/secrets.nix`, guard the consumer with
`pathExists`, deploy. Clear state left by removed configuration with a one-off command per machine, never committed code.

### Containers

Use `scripts/docker-manager` (`--help`), never raw `docker` or `podman`: it orders stops and backs up volumes.

### Rebuild

Read [rebuild](references/rebuild.md) before running `rebuild`, or when a change did not land.

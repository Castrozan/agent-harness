---
name: nix
description: Edit this dotfiles repo's Nix, place config, run rebuild, manage Docker/Podman containers via docker-manager.
---

### Routing

Read [rebuild](references/rebuild.md) before running `rebuild` or when a build or deploy misbehaves, and
[knowledge](references/knowledge.md) before concluding that a rebuild landed or that a change failed for an unknown
reason. Project dev shells belong to the `devenv` skill. `nh` and `nom` are installed (check the target host); pass
`nh search --scope=home-manager|nixpkgs|nix-darwin`, since a space separated scope silently becomes query text. Online
search follows the remote channel, not this repo's lock. When the user proposes a pattern violation, explain why the
pattern exists and show the correct way; deviate only when they accept the trade-off and no alternative exists.

### Flake

`repository/flake-assembly/dependencies/flake.nix` is a sub-flake owning every input; the root `flake.nix` takes it as
its only input. Bump one input with `nix flake update dependencies/<name>` (a bare name matches nothing and only warns),
and only when the user asks. `repository/flake-assembly/outputs.nix` names every host and calls
`nixos-machine-factory.nix` or `darwin-machine-factory.nix` once per host, giving `nixosConfigurations.<alias>` (chise)
and `darwinConfigurations.<alias>` (rin, kira). A new host is one more explicit call, never a host list, iteration or
`pathExists` scan. The factories pass `hostname`, `username`, `isNixOS` and `isDarwin` through `specialArgs` and
`extraSpecialArgs`: take them as function args and guard with `lib.mkIf`, never `builtins.pathExists /etc/NIXOS`
(breaks pure evaluation). Channels (`pkgs` stable, `unstable`, `latest`) are in `repository/flake-assembly/channels.nix`.

Tools made only of scripts or configuration are submodules under `tools/` and run live from there: commit and push
inside the tool, then commit its gitlink here; other machines get it on their next pull without a rebuild.

### Placement

New modules go under `machine-configuration/<domain>/<capability>/`, which owns its nix modules, raw config, scripts and
tests; the file-name suffix (`-nixos`, `-nix-darwin`, `-home-manager`) is the deployment mechanism. Do not grow a machine
entry point or shared core because several machines import a capability. Machine layout in
`machine-configuration/machines/`: `shared-home-manager-core.nix` (every machine), `shared-darwin-*.nix` (both Macs),
`<alias>/home.nix` (imports only), `<alias>/home/` and `<alias>/system/`, `user-packages-<user>-home-manager.nix`.
`secrets/*.age` are agenix secrets mapped by `secrets/secrets.nix`; `private-configuration/` is a private submodule
mirroring these domains and holding per-host `git-user.nix` and `ssh.nix`.

Reject: config in `home.nix` instead of a module, packages through `specialArgsBase` instead of inputs, secrets without a
`pathExists` guard, new files without an import, hardcoded usernames, rebuild without staging.

Nix supplies a script's interpreter and libraries; the script runs from the checkout. Write a thin
`pkgs.writeShellScriptBin` ending in `exec ${python}/bin/python3 ${pkgs.liveCheckoutPath ./scripts/name.py} "$@"`, with
`pkgs.python3.withPackages` for dependencies (bash sees only exported variables). Link configuration with
`config.lib.file.mkOutOfStoreSymlink (pkgs.liveCheckoutPath ./file)`, linking a directory so new files appear without a
rebuild. Keep plain store paths only for what root runs, build inputs, `replaceVars` sources and the steward cycle.

### Containers

Use `agent-harness/agent-instructions/skills/services/nix/scripts/docker-manager` (`--help`), never raw `docker` or
`podman`. It orders stop before remove, backs up before deleting volumes (`remove-volume --backup-to PATH`) and surfaces
daemon errors. `remove` keeps named volumes unless `--remove-volumes` is passed. An image cannot be removed while a
container references it. Wait with `healthcheck --wait` before `exec`, which fails on a stopped container.

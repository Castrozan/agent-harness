---
name: nix
description: Edit this dotfiles repo's Nix, place config, run rebuild, manage Docker/Podman containers. Use for .nix edits, rebuilds, placement.
---

### Routing

Read [rebuild](references/rebuild.md) before running `rebuild` or when a build or deploy misbehaves. Read
[knowledge](references/knowledge.md) before concluding that a rebuild landed or that a change failed for an unknown
reason. Project development shells belong to the `devenv` skill. `nh` (package and option search, pass
`--scope=home-manager`, `nixpkgs` or `nix-darwin`; a space separated scope silently becomes query text) and `nom` are
installed; check they exist on the target host. Online `nh` search follows the remote channel, not this repo's lock.

When the user proposes a pattern violation, explain why the pattern exists and show the correct way; deviate only when
they accept the trade-off and no alternative exists.

### Flake architecture

`repository/flake-assembly/dependencies/flake.nix` is a sub-flake owning every input; the root `flake.nix` takes it as
its only input. Bump one input with `nix flake update dependencies/<name>` (the bare name matches nothing and only
warns). Do not update flake inputs unless the user asks. `pkgs` is stable, `unstable` and `latest` come from
`repository/flake-assembly/channels.nix`.

`repository/flake-assembly/outputs.nix` names every host explicitly and calls `nixos-machine-factory.nix` or
`darwin-machine-factory.nix` once per host, producing `nixosConfigurations.<alias>` (chise) and
`darwinConfigurations.<alias>` (rin, kira). Adding a host is one more explicit call: never add a host list, attrset
iteration or `pathExists` directory scan, which hide which hosts exist. Each factory builds its own channels and threads
`hostname`, `username`, `isNixOS` and `isDarwin` through `specialArgs` and `extraSpecialArgs`; take them as function
args (`{ isNixOS, isDarwin, hostname, ... }:`) and guard with `lib.mkIf`. Never detect NixOS with
`builtins.pathExists /etc/NIXOS`, which breaks pure evaluation.

Tools made only of scripts or configuration are submodules under `tools/` and run live from there. Commit and push
inside the tool, then commit its gitlink here; other machines get it on their next pull without a rebuild.

### Placement

New reusable modules go under `machine-configuration/<domain>/<capability>/`, which owns its nix modules, raw config,
scripts and tests. The deployment mechanism is the file-name suffix: `-nixos`, `-nix-darwin` or `-home-manager`. Do not
grow a machine entry point or shared core because several machines import a capability.

Machine layout: `machine-configuration/machines/shared-home-manager-core.nix` is imported by every machine,
`shared-darwin-{home-manager,system-nix-darwin}.nix` by both Macs, `machines/<alias>/home.nix` is the per-machine entry
point (imports only), `machines/<alias>/home/` holds optional submodules, `machines/<alias>/system/` holds machine
system config, and `machines/user-packages-<user>-home-manager.nix` is a per-user package set. Per-user git and ssh
routers (`development/version-control/git-private-home-manager.nix`, `network/ssh/ssh-private-home-manager.nix`) source
`private-configuration/machines/<hostname>/git-user.nix` and `ssh.nix`.

`secrets/*.age` are agenix secrets and `secrets/secrets.nix` maps public keys. `private-configuration/` is a private
submodule mirroring these domains. `agent-harness/agent-instructions/` holds instruction surfaces and shared skills.

Reject: config in `home.nix` instead of a module, packages through `specialArgsBase` instead of inputs, secrets without
a `pathExists` guard, new files without an import, hardcoded usernames, rebuild without staging.

### Scripts and links

Nix supplies a script's interpreter and libraries; the script runs from the checkout. Write a thin
`pkgs.writeShellScriptBin` ending in `exec ${python}/bin/python3 ${pkgs.liveCheckoutPath ./scripts/name.py} "$@"`, with
`pkgs.python3.withPackages` for dependencies. Bash started this way sees only exported variables.

Link configuration with `config.lib.file.mkOutOfStoreSymlink (pkgs.liveCheckoutPath ./file)`; link a directory so new
files appear without a rebuild. Keep plain store paths only for what root runs, build inputs, `replaceVars` sources and
the steward cycle, which repairs a broken checkout and cannot depend on it.

To bump a pinned package version, use `nix-update` from nixpkgs where installed. Most package files are not flake
outputs, so point it at a scratch file importing the package. It exits 0 without changing packages built by
`fetchPrebuiltBinary`; bump those by hand.

### Containers

Use `agent-harness/agent-instructions/skills/services/nix/scripts/docker-manager` (see `--help`), never raw `docker` or
`podman`. It orders stop before remove, backs up before volume deletion (`remove-volume --backup-to PATH`) and surfaces
daemon errors. Removing a container does not delete its volumes unless `remove --remove-volumes` is passed. An image
cannot be removed while any container references it, and rebuilding under the same tag orphans the old image.

A running container is not ready for traffic: wait with `healthcheck --wait` before exec. `exec` fails on a stopped
container. Containers on a custom network cannot reach the default bridge directly. Exited containers' logs may be
truncated; bound queries with `logs --tail N --since DURATION`.

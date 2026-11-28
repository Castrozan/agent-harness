# Agent Harness

Agent integrations, shared skills, hooks, and evaluation tooling for Castrozan's dotfiles.

[Dotfiles](https://github.com/Castrozan/.dotfiles) pins this repository at `agent-harness/` and supplies the Nix modules and host settings it uses. Initialize the pinned checkout from the dotfiles root.

```sh
git submodule update --init -- agent-harness
```

Standalone CI exercises the A2A server and report publishing code. Dotfiles CI verifies the integrated harness, plugin distribution, and machine configurations.

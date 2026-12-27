---
description: Agent behavior instructions specific to the .dotfiles repository
alwaysApply: true
---

### Live checkout

A save here reaches every running agent at once, so each one must work. Load `nix` before adding files or touching Nix,
secrets or `rebuild`, and `agent-harness` before agent behavior.

Hooks commit each edit. Work on `main` and push before ending your turn; when behind, rebase, never stash, reset or
force-push. Restarting herdr or Rex needs Lucas's approval.

---
description: Agent behavior instructions specific to the .dotfiles repository
alwaysApply: true
---

### Live checkout

Everything here runs from this checkout: a save reaches every agent at once, so each save must work. Load `nix` before
adding files or touching Nix, secrets or `rebuild`, and `agent-harness` before agent behavior.

Hooks commit each edit. Work on `main` and push before ending your turn; when behind, rebase, never stash, reset or
force-push. A wrong `fleet-kernel` refusal is a missing example in its command law. Restarting herdr or Rex needs Lucas's
approval.

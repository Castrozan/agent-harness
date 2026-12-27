---
description: Agent behavior instructions specific to the .dotfiles repository
alwaysApply: true
---

### Live checkout

Everything here runs from this checkout: a save reaches every agent at once, so each save must work. Edit the owning
file here, never its deployed copy. Load `nix` before adding files or touching Nix, secrets or `rebuild`, and
`agent-harness` before agent behavior. Codex reads both under `agent-harness/agent-instructions/skills/`.

Hooks commit each edit and name what they could not. Work on `main` and push before ending your turn; when behind,
rebase, in a worktree if this tree is dirty. Never stash, reset or force-push here.

A wrong `fleet-kernel` refusal is a missing example in its command law, not something to phrase around. Restarting herdr
or Rex needs Lucas's explicit approval.

---
description: Agent behavior instructions specific to the .dotfiles repository
alwaysApply: true
---

### Live checkout

Each save reaches every running agent at once, so it must work. Load `nix` before adding files or touching Nix,
secrets or `rebuild`, and `agent-harness` before agent behavior.

Hooks commit each edit. Work on `main`, push before ending your turn; when behind, rebase, never stash, reset or
force-push. Restarting herdr or Rex needs Lucas's approval.

A faster program answers a command agents already type only through `standin`, from
[its own repository](https://github.com/Castrozan/standin), never through an alias or a wrapper here.

### Diagnosis

When a job, service or machine misbehaves, check `machine-status` before its logs.

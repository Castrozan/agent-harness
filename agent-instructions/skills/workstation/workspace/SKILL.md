---
name: workspace
description: Move Bash into another repo or its devenv shell; update its lock.
---

### Switching

Write an absolute path to `~/.local/state/agent-hooks/workspace-cwd` and a hook runs every Bash command there inside its
devenv. Only Bash moves. Delete the file when done, or it moves every later session too. For one command use
`devenv shell -- <command>`. For an unexplained build failure, delete `.devenv/` and `.devenv.flake.nix`.

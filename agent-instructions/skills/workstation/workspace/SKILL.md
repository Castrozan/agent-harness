---
name: workspace
description: Move Bash into another repo or its devenv shell; update its lock.
---

### Switching

Write an absolute path to `~/.local/state/agent-hooks/workspace-cwd` and a hook runs every Bash command there inside its
devenv. Only Bash moves, so give other tools absolute paths. Delete the file when done: it persists and silently moves
every later session.

### Devenv

Run one command with `devenv shell -- <command>`. `devenv update` often breaks a working project, so run it only when
needed and recover the lock from git. For an unexplained build failure, delete `.devenv/` and `.devenv.flake.nix`.

---
name: workspace
description: Move Bash into another repo or its devenv shell; update its lock.
---

### Switching

[`work-in`](scripts/work-in) moves every later Bash command into another directory and its devenv; only Bash moves. Undo
it when done, or it moves every later session too. For one command use that repository's own devenv shell instead. For
an unexplained build failure, delete `.devenv/` and `.devenv.flake.nix`.

---
name: workspace
description: Switch the Bash working directory to another repo or a project's devenv shell, update its lock, or clear stale state.
---

### Switching

Write an absolute path to `${XDG_STATE_HOME:-$HOME/.local/state}/agent-hooks/workspace-cwd` (create the parent with mode
0700 first). A PreToolUse hook then prepends `cd <dir> && direnv export` to every Bash command. Delete the file to
return to the original directory, always when done: it persists across sessions and restarts, and leaving it silently
redirects all future Bash commands in any session. Verify with `pwd`.

The hook only affects Bash. Read, Edit, Write, Glob and Grep resolve relative paths from the original session directory,
so use absolute paths with them in a switched workspace.

### Devenv

`devenv shell -- <command>` runs one command and exits; prefer it in scripts and CI, where an interactive shell never
returns. `devenv update` rewrites `devenv.lock` and a newer version regularly breaks a working project: update only when
something needs it, and recover by restoring the lock from git or another project. When a build fails for no visible
reason, `rm -rf .devenv/ .devenv.flake.nix` drops cached state and the next `devenv shell` rebuilds it. Never use
direnv; it is unreliable here, so call `devenv shell` directly.

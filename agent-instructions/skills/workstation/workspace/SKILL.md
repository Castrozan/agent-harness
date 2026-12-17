---
name: workspace
description: Switch the Bash working directory to another repo, or enter a project's devenv shell, update its lock, or clear its stale state. Use when work must run outside the primary repo or needs a devenv toolchain on PATH.
---

### Mechanism

Write an absolute path to `${XDG_STATE_HOME:-$HOME/.local/state}/agent-hooks/workspace-cwd` to switch. Create its parent
directory with mode 0700 first. A PreToolUse hook prepends `cd <dir> && direnv export` to every Bash command. Delete the
file to return to the original directory. Verify with `pwd` after switching.

### File operations trap

The hook only affects Bash. Read, Edit, Write, Glob, and Grep resolve relative paths from the original session directory
regardless of workspace state. Always use absolute paths for these tools when working in a switched workspace.

### Cleanup trap

The state file persists across sessions and survives restarts. Always delete the workspace state file when done with the
alternate workspace: leaving it active silently redirects all future Bash commands in any session.

### Devenv shell

`devenv shell` activates the environment interactively; `devenv shell -- <command>` runs one command and exits. Prefer
the second form in scripts and CI, where an interactive shell never returns.

### Devenv update trap

`devenv update` rewrites `devenv.lock`, and a newer version regularly breaks a project that was working, so update only
when something needs it. Recover by restoring the previous lock from git or copying a working one from another project.

### Devenv stale state

When a build fails for no visible reason, `rm -rf .devenv/ .devenv.flake.nix` drops the cached state and the next
`devenv shell` rebuilds it.

### Direnv

Never use direnv. It is unreliable here and costs more debugging than it saves; call `devenv shell` directly.

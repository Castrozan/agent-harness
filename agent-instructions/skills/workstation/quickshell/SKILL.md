---
name: quickshell
description: Implement, debug and test the Impasto shell and Quickshell window switcher and workspace overview on chise (QML, IPC).
---

### Desktop shell

Impasto is the only desktop shell on chise: built from the `impasto` flake input (the Castrozan/impasto fork, edited in
its own clone) and run as `impasto-shell.service`. Call it with `impasto-shell ipc --any-display call TARGET FUNCTION`.
Its notes and feature map live in `machine-configuration/desktop/desktop-environments/quickshell/impasto/README.md`.

Two Quickshell services run beside it. `quickshell-switcher.service` is the window switcher (`qs -c switcher ipc
--any-display call switcher open|next|prev|confirm|cancel`). `quickshell-overview.service` is the workspace overview
(`qs -c overview ipc --any-display call overview toggle|open|close`); it reads colors from
`~/.config/hypr-theme/current/theme/quickshell-overview-colors.json` (the switcher has its own
`quickshell-switcher-colors.json`) with live file watching, and its grid config lives in `overview/config.json` of the
Castrozan quickshell-workspace-tools repo. Theme-to-M3 mapping is in `Appearance.qml:applyHyprTheme()`.

### Traps

Always pass `ipc --any-display`: the systemd service registers its display as `wayland,wayland-1` while callers see
only `wayland-1`, so the default filter rejects the match with "No running instances". Discover targets with
`qs ipc --any-display -c switcher show`. Prefer IPC show commands over hover simulation for popouts.

Config directories are nix-managed symlinks: change files in the repo, use the nix skill to rebuild, then restart the
service via systemctl. Never use pkill on quickshell processes. After a restart verify the symlinks still point at
current dotfiles, not a cached store path. A QML syntax error in any imported file prevents the whole shell from loading:
read the journal first. Invisible components: check z-order, dimensions and the Region mask list. Adding an interactive
area without adding it to the mask list makes it visible but unclickable.

Mixing color systems or shape-fill versus stroke properties compiles fine and renders wrong with no error; read the
imports and neighboring code to learn which system a layer uses. A `PathArc` direction (Clockwise or Counterclockwise)
renders either way but the wrong one takes the long way around: match the convention of existing arcs. Missing `qmldir`
entries produce "module not installed" errors that look like missing packages.

After visual changes: restart, wait 2 seconds, trigger the state via IPC, screenshot with grim and read the file.

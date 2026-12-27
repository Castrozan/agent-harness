---
name: quickshell
description: Implement, debug and test the Impasto shell and Quickshell switcher and overview on chise (QML, IPC).
---

### Services

Impasto is the only desktop shell on chise, built from the `impasto` flake input (the Castrozan/impasto fork, edited in
its own clone) and run as `impasto-shell.service`; call it with `impasto-shell ipc --any-display call TARGET FUNCTION`.
Its notes live in `machine-configuration/desktop/desktop-environments/quickshell/impasto/README.md`.

Beside it run `quickshell-switcher.service` (`qs -c switcher ipc --any-display call switcher open|next|prev|confirm|cancel`)
and `quickshell-overview.service` (`qs -c overview ipc --any-display call overview toggle|open|close`). The overview reads
`~/.config/hypr-theme/current/theme/quickshell-overview-colors.json` with live file watching (the switcher has
`quickshell-switcher-colors.json`); its grid config is `overview/config.json` in the Castrozan quickshell-workspace-tools
repo, and theme-to-M3 mapping is `Appearance.qml:applyHyprTheme()`.

### Traps

Always pass `ipc --any-display`: the systemd service registers its display as `wayland,wayland-1` while callers see only
`wayland-1`, so the default filter fails with "No running instances". Discover targets with
`qs ipc --any-display -c switcher show`, and prefer IPC show commands over hover simulation.

Config directories are nix-managed symlinks: change files in the repo, rebuild with the nix skill, restart via systemctl,
never pkill, and verify the symlinks still point at current dotfiles rather than a cached store path. A QML syntax error
in any imported file stops the whole shell from loading: read the journal first. For invisible components check z-order,
dimensions and the Region mask list; an interactive area missing from the mask list is visible but unclickable.

Mixed color systems and fill-versus-stroke shape properties compile and render wrong with no error: read the file's
imports first. A wrong `PathArc` direction renders the long way around, so match existing arcs. Missing `qmldir` entries
give "module not installed" errors that look like missing packages. To verify visually: restart, wait 2 seconds, trigger
the state via IPC, screenshot with grim and read the file.

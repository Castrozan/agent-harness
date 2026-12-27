---
name: quickshell
description: Chise's Impasto shell, switcher, overview (QML).
---

### Services

QML changes not showing: `rebuild` regenerates the Nix-managed symlinks, then restart the unit with systemctl, never
kill it.

Impasto, edited in its own clone of `Castrozan/impasto`, runs as `impasto-shell.service`, with `quickshell-switcher` and
`quickshell-overview`. Its notes are in
`machine-configuration/desktop/desktop-environments/quickshell/impasto/README.md`.

Trigger a state with `qs -c overview ipc --any-display call overview toggle` and take a `grim` screenshot; `show` lists
the calls; without `--any-display` they fail.

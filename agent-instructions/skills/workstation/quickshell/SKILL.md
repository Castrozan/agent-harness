---
name: quickshell
description: Chise's Impasto shell, switcher, overview (QML).
---

### Services

Impasto, edited in its own clone of `Castrozan/impasto`, runs as `impasto-shell.service`, with `quickshell-switcher` and
`quickshell-overview`. Read `machine-configuration/desktop/desktop-environments/quickshell/impasto/README.md` first.

QML changes not showing: `rebuild` regenerates the Nix-managed symlinks, then restart the unit with systemctl, never
kill it. Trigger a state with `qs -c overview ipc --any-display call overview toggle` and take a `grim` screenshot;
`show` lists the calls, and without `--any-display` they fail with "No running instances".

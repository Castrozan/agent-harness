---
name: quickshell
description: Edit, debug and test chise's Impasto shell, switcher, overview (QML).
---

### Services

Impasto, edited in its own clone of `Castrozan/impasto`, runs as `impasto-shell.service`, with `quickshell-switcher` and
`quickshell-overview` beside it. Read `machine-configuration/desktop/desktop-environments/quickshell/impasto/README.md`
first.

QML changes not showing: `rebuild` regenerates the Nix-managed symlinks, then restart the unit through systemctl, never
kill it. Trigger a state with `qs -c overview ipc --any-display call overview toggle` and take a `grim` screenshot;
`show` lists the calls, and without `--any-display` they fail with "No running instances".

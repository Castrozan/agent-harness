---
name: quickshell
description: Chise's Impasto shell, switcher, overview (QML).
---

### Services

When a QML change does not show, `rebuild` first, since it regenerates the Nix-managed symlinks, then restart the unit
with systemctl, never kill it.

Impasto, edited in its own clone of `Castrozan/impasto`, runs beside `quickshell-switcher` and `quickshell-overview`. Its
notes, with the calls that trigger each state, are in
`machine-configuration/desktop/desktop-environments/quickshell/impasto/README.md`. Look at every state you changed in a
screenshot.

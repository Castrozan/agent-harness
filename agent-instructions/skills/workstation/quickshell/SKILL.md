---
name: quickshell
description: Edit, debug and test chise's Impasto shell, switcher, overview (QML).
---

### Services

Impasto, edited in its own clone of `Castrozan/impasto`, runs as `impasto-shell.service`; the switcher and overview run
beside it as `quickshell-switcher` and `quickshell-overview`. Read
`machine-configuration/desktop/desktop-environments/quickshell/impasto/README.md` first.

### Traps

Always pass `ipc --any-display`, or calls fail with "No running instances"; `ipc show` lists the targets. Restart
through systemctl, never pkill. One QML syntax error in any import stops the whole shell: read the journal first. An
area missing from the mask Region is visible but not clickable. Missing `qmldir` entries read as "Module not installed".

To check a change, restart, wait two seconds, trigger the state over IPC and take a `grim` screenshot.

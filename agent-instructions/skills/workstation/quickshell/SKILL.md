---
name: quickshell
description: Edit, debug and test chise's Impasto shell, switcher, overview (QML).
---

### Services

Impasto, edited in its own clone of `Castrozan/impasto`, runs as `impasto-shell.service`, with `quickshell-switcher` and
`quickshell-overview` beside it. Read `machine-configuration/desktop/desktop-environments/quickshell/impasto/README.md`
first.

Always pass `ipc --any-display`, or calls fail with "No running instances"; `ipc show` lists the targets. Restart
through systemctl. One QML syntax error in any import stops the whole shell. An area missing from the mask Region is
visible but not clickable. To check a change, restart, wait two seconds, trigger the state over IPC and take a `grim`
screenshot.

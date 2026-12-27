---
name: obsidian
description: Obsidian vault layout, the capture inbox owned by the ril skill, the Second Brain, and headless sync.
---

### Vault

The path is `$OBSIDIAN_HOME`, set in the session environment. Directory names carry spaces, so quote every shell path.
`ReadItLater Inbox/` is where the capture hotkey drops saved links; `Second Brain/` is where durable knowledge is
filed.

### Capture inbox

The inbox belongs to the `ril` skill and its `ril` CLI. It groups captures into pull requests where Lucas decides each
one, then drops it, files it in the Second Brain or dispatches it to a work session, and only then marks it done. Never
summarize, rate or tag a capture from here: an annotated capture reads as worked while nothing was learned or adopted.

### Second Brain

It has its own authoritative CONTRIBUTING contract inside the vault. Read it before writing an entry rather than
recalling its structure.

### Sync

The vault syncs on every host through a scheduled single-pass `obsidian-headless-sync` about every 5 minutes, so the
app need not be open and an edit lands within roughly that window. Linux runs a systemd user timer plus oneshot
service, macOS a launchd agent on a 300 second interval. Concurrent runs contend, so a sync log complaining about
another instance is normal rather than a fault.

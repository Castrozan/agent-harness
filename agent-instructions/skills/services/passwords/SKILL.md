---
name: passwords
description: Get, store or confirm Lucas's passwords in Bitwarden with bw.
---

### Session

Export both in the shell that runs `bw`, or it reads another, locked vault: `export BITWARDENCLI_APPDATA_DIR="$(jq -r
'.personal.applicationDataDirectory' ~/.config/bitwarden-cli/accounts.json)"` and `export BW_SESSION="$(bw-session)"`.
Other accounts in that file go by name to `bw-session`. Repeat when `bw` says it is locked or not logged in.

### Reading and writing

When `bw get password <query>` finds several, choose an id from `bw list items --search <term>`; run `bw sync` if a new
item is missing. Store with `bw get template item | jq '<fields>' | bw encode | bw create item`.

Use a password inline, never in chat, logs or files; to confirm one, show its first character and length.

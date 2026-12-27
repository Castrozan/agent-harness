---
name: passwords
description: "Bitwarden vault access via the `bw` CLI and `bw-session`. Use when retrieving, storing or confirming a password or credential."
---

### Session

Lucas's passwords live in a hosted Bitwarden account; `bw` is installed on every host and is the sole password store.
Before any `bw` read or write, export the account's data directory and mint a session in the same shell:
`export BITWARDENCLI_APPDATA_DIR="$(jq -r '.personal.applicationDataDirectory' ~/.config/bitwarden-cli/accounts.json)";
export BW_SESSION="$(bw-session)"`. `bw-session` logs in with the API key and unlocks with the master password from
agenix, without prompts. It exports the directory only inside its own process, so a caller that skips the export reads
the untouched default vault, where every command answers `locked` even though the unlock worked.

Other accounts in that registry file are selected by passing their name to `bw-session`; `personal` is the default.
Re-run when `bw` reports `Vault is locked` or `not logged in`.

### Reading and writing

`bw get password|username|totp|item <query>` (item gives full JSON). It fails with `More than one result found` when
items share a domain: use `bw list items --search <term>` and pass the chosen `.id`. Run `bw sync` if a fresh item is
missing. Store with `bw get template item | jq '.name="X" | .login.username="u" | .login.password="p"' | bw encode |
bw create item`; edit with `bw edit item <id>` (base64 JSON on stdin). Writes sync automatically.

### Handling

Use retrieved passwords inline. Never echo full values into chat, logs or committed files; when confirming a lookup,
show the first character plus the length. The master password and API key are root credentials that live only in
agenix; never reproduce them elsewhere.

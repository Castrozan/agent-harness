---
name: arr-stack
description: Manage the chise media stack: Jellyfin friends, Jellyseerr requests, downloads, Suwayomi manga. Use for media requests or users.
---

### Commands

`arr-users` (friend accounts), `arr-status [title]` (one line per request with stage and progress) and `arr-media`
(public movie and TV requests) exist on chise only; read each `--help`. For `arr-media`, search the title, match year
and media type, then request with the returned TMDB ID; TV needs explicit seasons or all seasons. Ask when a title is
ambiguous. A successful request means queued or approved, not downloading or finished: check `status` before claiming
availability. `cancel` withdraws only the request record; say downloads and library files are unchanged. Guests may
search, request, check and withdraw through Monster; never substitute another command when one fails.

`arr-media remove` deletes a public movie or whole TV series from the library through Radarr or Sonarr, for the verified
Discord operator only. Match title, year and media type first, clarify ambiguous deletion intent, and report accurately:
neither request nor removal means torrent data was purged.

### Accounts

A friend is one Jellyfin account; Jellyseerr authenticates against Jellyfin with local signup off. `arr-users create`
makes the Jellyfin user and imports it into Jellyseerr, so never create a separate Jellyseerr login. The generated
password prints once and cannot be read back, only reset: relay it that turn and never claim to recall it later.
`arr-users` refuses to delete, disable or reset any administrator or the Jellyfin service user; never work around that.

Library visibility and friend permissions are declared in the host's `services.arrStack.accounts` and re-applied on
every rebuild, administrators included (`EnableAllFolders: false` plus an explicit `EnabledFolders`). Edit those Nix
options, never a Jellyfin or Jellyseerr dashboard: dashboard edits are erased on the next rebuild. Every Jellyseerr
account request-and-auto-approves with one declared administrator, so requesting from an admin session bypasses
per-account request routing: log in as the intended account. Jellyfin admin access is an agenix secret.

### Status and manga

`arr-status` shows `processing (download chain idle)` when the supervisor has stopped the download chain, and
`tmdb:<id>` for an unresolved title; only Jellyseerr being unreachable is a hard failure. An arr app holds a title under
one root folder, so a title already held makes a new request fail rather than move. Report only what the user asked
about, not the full listing.

Manga is a separate pipeline (Suwayomi) that never touches Jellyseerr, Prowlarr, the arr apps or the torrent client;
Jellyseerr has no manga type, so never search for a way to request it there. Suwayomi's download format, path, bind
address and web UI source are declared in its Compose service, so UI changes may revert on restart: edit the stack
module. Its HTTP port is tailnet bound and the public hostname sits behind Cloudflare Access; it has no app login. Source
logins go through the browser inside the server (globe icon). When its WebView dies after an upstream Chromium bump,
`ldd` the downloaded `libcef.so` for newly missing sonames and add them to the library path the manga module declares.

### Debugging

A request pending forever is usually a search that ran while zero indexers were active; the arr apps never retry an empty
search, so re-run it once indexers are back. A finished download that never imports is usually a title mismatch, and the
blocking queue item appears only when unknown items are explicitly included in the queue query. A Jellyfin spinner on a
title opened first is ffmpeg extracting subtitles, cached afterwards. A password manager showing no credential for these
apps usually has a global exact URI match, which kills autofill for every URL with a path.

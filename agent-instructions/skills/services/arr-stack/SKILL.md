---
name: arr-stack
description: Manage the chise media stack, including Jellyfin friends, Jellyseerr requests, downloads, Suwayomi manga. Use for media requests or users.
---

### Commands

`arr-users` (friend accounts), `arr-status [title]` and `arr-media` (public movie and TV requests) exist on chise only;
read each `--help`. For `arr-media`, search the title, match year and media type, then request with the returned TMDB
ID; TV needs explicit seasons or all seasons. Ask when a title is ambiguous. A successful request means queued or
approved, not downloading: check `status` before claiming availability. `cancel` withdraws only the request record; say
downloads and library files are unchanged. Guests may search, request, check and withdraw through Monster; never
substitute another command when one fails.

`arr-media remove` deletes a public movie or whole TV series from the library through Radarr or Sonarr, for the verified
Discord operator only. Match title, year and media type first, clarify ambiguous intent, and report accurately: neither
request nor removal means torrent data was purged.

### Accounts

A friend is one Jellyfin account; Jellyseerr authenticates against Jellyfin. `arr-users create` makes the Jellyfin user
and imports it into Jellyseerr, so never create a separate Jellyseerr login. The generated password prints once and
cannot be read back, only reset: relay it that turn. `arr-users` refuses to delete, disable or reset an administrator
or the Jellyfin service user; never work around that.

Library visibility and permissions are declared in the host's `services.arrStack.accounts` and re-applied on every
rebuild, administrators included. Edit those Nix options, never a Jellyfin or Jellyseerr dashboard: dashboard edits are
erased on the next rebuild. Requesting from an admin session bypasses per-account request routing: log in as the
intended account.

### Status, manga, debugging

`arr-status` shows `processing (download chain idle)` when the supervisor has stopped the download chain; only
Jellyseerr being unreachable is a hard failure. An arr app holds a title under one root folder, so a title already held
makes a new request fail. Report only what the user asked about.

Manga is a separate pipeline (Suwayomi) that never touches Jellyseerr or the arr apps; Jellyseerr has no manga type, so
never look for a way to request it there. Its download format, path and bind address are declared in its Compose
service, so UI changes may revert on restart: edit the stack module. Its public hostname sits behind Cloudflare Access
and it has no app login; source logins go through the browser inside the server. If its WebView dies after a Chromium
bump, `ldd` the downloaded `libcef.so` for newly missing sonames and add them to the manga module's library path.

A request pending forever is usually a search that ran while zero indexers were active; the arr apps never retry an
empty search, so re-run it by hand. A finished download that never imports is usually a title mismatch, visible only
when unknown items are included in the queue query. A password manager showing nothing for these apps usually has a
global exact URI match, which kills autofill for every URL with a path.

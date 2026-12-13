---
name: twitter
description: Scrape X/Twitter posts, profiles, search results, followers, and trends. Use when user shares x.com or twitter.com URLs, asks to find tweets, check Twitter/X profiles, search X, monitor accounts, post tweets, or extract Twitter data.
---

### Tool selection

Three commands, none touching a browser. `grok-search` asks Grok through the Grok client signed in to Lucas's
subscription: default to it for search, community sentiment and analysis, and add `--deep` for multi-search research.
`twikit-cli` reads and writes Lucas's own X account as JSON: posts, profiles, timeline, bookmarks, Communities, Lists,
trends, keyword volume and Spaces as text. `x-digest` writes a one-day digest note per topic. Run each with `--help` for its commands.

### Grok research prompts

Ask Grok to search X explicitly, name the time window, and request each post's URL, author handle, and date; otherwise
it may answer from memory. `--json` returns the answer, every X post it cited under `xposts`, and the tokens the call
spent. Treat Grok's synthesis as a lead and confirm decisive claims by fetching those posts with `twikit-cli tweet`.

### Grok traps

Exit code 2 means the Grok client is signed out: tell Lucas to run `grok login --device-auth` and confirm the printed
code, never open a browser for him. Every call spends the subscription allowance, `--deep` several times more, so keep
deep research for questions that need it. On a rate limit retry with `--mode auto`.

### Communities and Lists

Find a Community with `community-search`, then read it with `community-posts` or `community-search-posts`; find a List
with `list-search`, then read `list-posts`. `keyword-trend` counts a term's posts per day, and a day marked `capped`
holds at least that many. `bookmarks-to-inbox` copies new bookmarks into the reading inbox once each.

### Spaces

Find a Space with `space-search`, or take the ID or URL from a post. `space-transcript` turns a slice of a live or
replayable Space into text; pick the slice with `--start` and `--seconds`, both in seconds, because the opening minutes
are usually music. The transcription model is English only. An ended Space without a replay has no audio to read.

### Writes need Lucas

`post`, `community-join`, `list-create`, `list-add-member`, `list-remove-member`, `like`, `retweet`, `bookmark` and
`dm` act as Lucas in public. Show him the exact text or target and get his confirmation in this conversation before
each one. `post --long` publishes a long post; X Articles have no route here.

### Twikit auth

`twikit-cli` uses the cookies in its own cookie file, seeded from the agenix secret. When X rejects them, tell Lucas
they expired; when an X change breaks the library, fall back to `grok-search`.

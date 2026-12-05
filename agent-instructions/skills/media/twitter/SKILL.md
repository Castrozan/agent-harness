---
name: twitter
description: Scrape X/Twitter posts, profiles, search results, followers, and trends. Use when user shares x.com or twitter.com URLs, asks to find tweets, check Twitter/X profiles, search X, monitor accounts, post tweets, or extract Twitter data.
---

### Tool selection

Two backends. Default to `grok-search` for search, community sentiment, and analysis: it asks Grok on grok.com through
Lucas's Grok Premium session in Chrome Global, so Grok searches X live at no per-call cost. Use `twikit-cli` for raw
JSON, exact post or profile data, write operations, and personal account access such as timeline, bookmarks, and
followers. Run each tool with `--help` for commands and flags.

### Grok research prompts

Ask Grok to search X explicitly, name the time window, and request each post's URL, author handle, and date; otherwise
it may answer from memory. `--json` adds every post Grok searched with its text and view count, which is the evidence to
rank and quote. Treat Grok's synthesis as a lead and confirm decisive claims against those posts.

### Grok traps

`grok-search` attaches through `chrome-devtools`; exit code 2 means the attach failed, so connect through the browser
skill and retry. One DevTools worker rejects overlapping commands, so run queries sequentially. Expert mode is the
default; on rate limits retry with `--mode auto`.

### Twikit auth

`twikit-cli` uses cookies from the OpenCLI `default` profile; run `twikit-cli extract-cookies` when they expire. When
an X change breaks twikit, fall back to `grok-search`.

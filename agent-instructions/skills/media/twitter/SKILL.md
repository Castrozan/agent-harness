---
name: twitter
description: Scrape X/Twitter posts, profiles, search results, followers, and trends. Use when user shares x.com or twitter.com URLs, asks to find tweets, check Twitter/X profiles, search X, monitor accounts, post tweets, or extract Twitter data.
---

### Tool selection

Two backends. Default to `opencli grok ask` for search, community sentiment, and analysis: it drives grok.com on
Lucas's Grok Premium session, which searches X in real time and answers with post links at no per-call cost. Use
`twikit-cli` for raw JSON, exact post or profile data, write operations, and personal account access such as timeline,
bookmarks, and followers. Run each tool with `--help` for commands and flags.

### Grok research prompts

Pass `--new true` so earlier conversations never leak into the answer, and raise `--timeout` for broad sweeps. Ask
Grok to search X explicitly, name the time window, and return each post's URL, author handle, and date; without those
it summarizes from memory. Treat its synthesis as a lead and confirm decisive posts with `twikit-cli` or the URL.

### Auth traps

Both backends read the OpenCLI `default` profile. Grok answers `AUTH_REQUIRED` when its grok.com session is missing;
run `opencli-run --headed -- opencli grok login` and let Lucas sign in. `twikit-cli` uses cookies; run
`twikit-cli extract-cookies` to copy them from that profile when they expire. One OpenCLI job owns a profile at a
time, so run Grok queries sequentially and retry after a concurrent job finishes.

### Troubleshooting

Twikit broken by an X change: fall back to Grok. Grok answer without links: re-ask for post URLs. Grok timeouts:
raise `--timeout` or split the question.

---
name: twitter
description: Read X/Twitter posts, profiles, search, trends and Spaces, or post as Lucas. Use for x.com or twitter.com URLs and Twitter data.
---

### Tools

Two commands, neither touching a browser; run each with `--help`. `grok-search` asks Grok through the Grok client signed
in to Lucas's subscription: default for search, community sentiment and analysis, with `--deep` for multi-search
research. `twikit-cli` reads and writes Lucas's own X account as JSON: posts, profiles, timeline, bookmarks, Communities,
Lists, trends, keyword volume and Spaces. Notes and saved links belong to `ril`, never to these commands.

Ask Grok to search X explicitly and name the time window, and request each post's URL, author handle and date;
otherwise it may answer from memory. `--json` returns the answer, every cited post under `xposts` and the tokens spent.
Treat Grok's synthesis as a lead and confirm decisive claims by fetching the posts with `twikit-cli tweet`.

Exit code 2 means the Grok client is signed out: tell Lucas to run `grok login --device-auth` and confirm the printed
code; never open a browser for him. Every call spends subscription allowance and `--deep` several times more, so keep it
for questions that need it. On a rate limit retry with `--mode auto`.

### Reading

Find a Community with `community-search`, then `community-posts` or `community-search-posts`; find a List with
`list-search`, then `list-posts`. `keyword-trend` counts a term's posts per day; a day marked `capped` holds at least
that many. Find a Space with `space-search` or take the ID or URL from a post; `space-transcript` turns a slice into
text, picked with `--start` and `--seconds` (the opening minutes are usually music). Transcription is English only, and
an ended Space without a replay has no audio.

### Writing

`post`, `like`, `retweet`, `bookmark`, `dm`, `community-join`, `list-create`, `list-add-member` and
`list-remove-member` act on Lucas's account. `post --long` publishes a long post; X Articles have no route here.

`twikit-cli` uses cookies in its own cookie file, seeded from the agenix secret. When X rejects them, tell Lucas they
expired; when an X change breaks the library, fall back to `grok-search`.

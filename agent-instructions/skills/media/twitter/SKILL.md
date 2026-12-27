---
name: twitter
description: Read X/Twitter posts, profiles, trends, Spaces, or post as Lucas.
---

### Tools

`grok-search` asks Grok on Lucas's subscription: use it for search, sentiment and analysis, saying "search X" with a
time window and asking for each post's URL, author and date, or it may answer from memory. Confirm decisive claims with
`twikit-cli tweet`. `--deep` spends several times the allowance. Exit code 2 means it is signed out: have Lucas run
`grok login --device-auth` and confirm the code. On a rate limit retry with `--mode auto`.

`twikit-cli` reads Lucas's own account as JSON, including Communities, Lists and Spaces; see `--help`. A `keyword-trend`
day marked `capped` holds at least that many. `space-transcript` is English only and needs a replay. When X rejects its
cookies, tell Lucas they expired.

`post`, `like`, `retweet`, `dm` and the other write commands act publicly as Lucas. X Articles have no route here.

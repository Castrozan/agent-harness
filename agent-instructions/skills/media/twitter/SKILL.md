---
name: twitter
description: Read X/Twitter posts, profiles, trends, Spaces, or post as Lucas.
---

### Tools

`grok-search` asks Grok on Lucas's subscription: say "search X" with a time window and ask for each post's URL, author
and date, or it may answer from memory. `--deep` spends several times the allowance. Exit code 2 means signed out: have
Lucas run `grok login --device-auth` and confirm the code. On a rate limit retry with `--mode auto`.

`twikit-cli --help` reads Lucas's own account: posts, Communities, Lists, trends and Spaces, whose `space-transcript` is
English only and needs a replay. When X rejects its cookies, tell Lucas they expired. `post`, `like`, `retweet`, `dm`
and the other write commands act publicly as him.

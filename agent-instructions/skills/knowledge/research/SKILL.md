---
name: research
description: Search the web. Look up best practices, outside facts, comparisons, digests.
---

### Method

Settle a single fact with `agent-api run web.search "QUESTION"`. For anything wider, deep `grok-search` from the
`twitter` skill comes first, covering X and the web on Lucas's subscription; check its claims at the cited pages. Run
two to four searches from different sides, one against the likely answer. Give each important claim its link and exact
date, marked sourced or inferred.

For "catch me up", a digest or a community pulse, run `dotfiles-research-pulse` with the seed accounts in
`research-pulse-seed-accounts.json`. Say when its `sourcesHit` is low.

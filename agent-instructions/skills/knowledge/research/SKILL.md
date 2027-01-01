---
name: research
description: Search the web. Look up best practices, outside facts, comparisons, digests.
---

### Method

Settle a single fact with `agent-api run web.search "QUESTION"`. For anything harder, hunt the bleeding edge, the best
of the best:

Cast 50 agents, `agent-api run agent.swarm --model opencode-go/deepseek-v4.1-flash --effort high`, across the web,
scouring the literature, from niche white papers to forgotten blog posts, for any possibly useful information. Each gets
its own angle, some against the likely answer, and returns links with exact dates. Keep the default eight at a time:
each takes 400 MB. Deep `grok-search` from the `twitter` skill covers X.

Feed the answers to one `opus` agent at `xhigh` to synthesize, check the deciding claims at their pages, then run
experiments or prototypes on what came out best.

For "catch me up" or a community pulse, run `dotfiles-research-pulse` with the accounts in
`research-pulse-seed-accounts.json`. Say when its `sourcesHit` is low.

---
name: research
description: Search the web. Look up best practices, outside facts, comparisons, digests.
---

### Method

Match the effort to the question, casting as many agents as you think it needs:

- A single fact: `agent-api run web.search "QUESTION"`, no agents.
- A comparison or best practice: a few agents, whose answers you weigh yourself.
- A hard or bleeding-edge question, where the best of the best matters: a wide swarm, up to 50. Feed its answers to one
  `opus` agent at `xhigh` to synthesize, then run experiments or prototypes on what came out best.

Cast with `agent-api run agent.swarm --model opencode-go/deepseek-v4.1-flash --effort high`, across the web, scouring
the literature, from niche white papers to forgotten blog posts, for any possibly useful information. Each gets its own
angle, some against the likely answer, and returns links with exact dates. They run on chise and share one limit with
every session, so never add `--directory` or a local path. Deep `grok-search` from the `twitter` skill covers X. Check
the deciding claims at their pages.

Read a page, or a feed such as GitHub's `releases.atom`, with `agent-api run web.extract URL` instead of stripping HTML
yourself. It prints both ends of a long page and the path of the whole text.

For "catch me up" or a community pulse, run `dotfiles-research-pulse` with the accounts in
`research-pulse-seed-accounts.json`. Say when its `sourcesHit` is low.

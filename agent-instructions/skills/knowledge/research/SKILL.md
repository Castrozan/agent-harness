---
name: research
description: Research current outside information, compare options, catch me up.
---

### Method

State the decision being made and how current the answer must be; ask only when a missing assumption blocks it. Start
with two to four searches that attack different sides, one of them against the likely answer. `grok-search --deep` from
the `twitter` skill comes first, since it covers X and the web on Lucas's subscription; check its claims at the pages it
cites. Prefer primary sources, and secondary ones only for adoption, price or criticism.

Keep each important claim with its link and exact date, marked as sourced or inferred, and confirm surprising or numeric
ones twice. When sources disagree, say which carries more weight. Stop when the evidence settles the question, and lead
with the answer.

### Digests

For "catch me up", a digest or a community pulse, run `dotfiles-research-pulse --topic <topic> --accounts <from
research-pulse-seed-accounts.json> --max_items <count>`, then the `dotfiles-workflow-wait` it names while it prints
`still running`. Relay the digest and say when `sourcesHit` is low or `itemCount` empty. If it cannot run, sweep the
same sources yourself.

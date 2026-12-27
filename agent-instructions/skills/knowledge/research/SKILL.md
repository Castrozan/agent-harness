---
name: research
description: Research current external information, comparisons, decisions, or themed digests; "catch me up"; not local repo search.
---

### Intake

Define the exact question before searching: the decision being made, which options matter, what geography or environment
applies, and how current the answer must be. Convert broad asks into one of four shapes: current-state answer,
comparison, recommendation, or timeline. If one missing assumption blocks progress, ask once; otherwise state the
smallest useful assumptions and proceed.

### Sources

Prefer primary sources for factual claims: official documentation, vendor pages, maintainers, repositories, standards
bodies, papers, changelogs, first-party announcements. Use secondary sources to validate adoption, pricing, practitioner
experience or criticism. For unstable topics favor recent sources and capture the exact publication or effective date
for every decisive source.

Make `grok-search --deep` from the twitter skill the first external route: it runs on Lucas's Grok subscription and
searches X and the web live. Check its decisive claims against the posts and pages it cites, then widen with other
routes. For practitioner sentiment read the matching X Community or List with `twikit-cli`.

### Workflow and evidence

Start with 2-4 varied searches attacking different parts of the question: the direct topic, the likely alternatives,
recent updates, and one disconfirming angle. Expand only on results that can support a concrete claim, and stop when the
evidence answers the question, explains the main tradeoffs and justifies a recommendation.

Track each important claim with its link, exact date, and whether it is sourced fact or your inference. Verify
high-stakes, fast-moving, surprising or quantitative claims across multiple credible recent sources. When sources
disagree, say which is more authoritative and keep the uncertainty visible. Lead with the answer, use absolute dates and
exact links, and separate sourced facts from your synthesis.

### Research pulse

For a research digest, community pulse or "catch me up" request, extract the topic verbatim, read
`research-pulse-seed-accounts.json`, and run `dotfiles-research-pulse --topic <topic> --accounts <comma-separated
accounts> --max_items <count>`, which runs the `research-pulse` Archon workflow on your own harness. When it prints
`still running`, run the `dotfiles-workflow-wait` command it names. Relay its digest and disclose low `sourcesHit` or
empty `itemCount`; when it cannot run, perform the same source sweep directly. Treat the seed accounts as a relevance
hint, never a source allowlist, deduplicate by underlying item, and rank by topic fit instead of padding the result.

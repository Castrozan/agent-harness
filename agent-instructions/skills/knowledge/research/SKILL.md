---
name: research
description: Research current external information, comparisons, decisions, or themed digests. Use for latest facts, evaluation, verification, "catch me up", or community pulses; not local repository search.
---

### Core evidence authority

Core [evidence](../../../core-rules/core.md#evidence) owns consequential epistemic judgment and core
[autonomy](../../../core-rules/core.md#autonomy) owns the threshold for asking. This skill owns the bounded source
selection, currency, comparison, and citation procedure for external research.

### Research intake

Define the exact question before searching: what decision is being made, which options matter, what geography or
environment applies, and how current the answer must be. Convert broad asks into one of four shapes: current-state
answer, comparison, recommendation, or timeline. If one missing assumption blocks progress, ask once; otherwise state
the smallest useful assumptions and proceed.

### Source strategy

Prefer primary sources for factual claims: official documentation, vendor pages, maintainers, repositories, standards
bodies, papers, changelogs, and first-party announcements. Use secondary sources to validate adoption, pricing,
practitioner experience, or criticism. For unstable topics, favor recent sources and capture the exact publication
or effective date for every decisive source.

Make `grok-search --deep` from the twitter skill the first external route for a research question: it runs on
Lucas's Grok subscription and searches X and the web live. Check its decisive claims against the posts and pages it
cites, then widen with other search routes. For practitioner sentiment, read the matching X Community or List with
`twikit-cli`.

### Research workflow

Start with 2-4 varied searches that attack different parts of the question: the direct topic, the likely alternatives,
recent updates, and one disconfirming angle. Expand only on results that can support a concrete claim. Stop when you
have enough evidence to answer the question, explain the main tradeoffs, and justify a recommendation without padding.

### Evidence handling

Track each important claim with its supporting link, exact date, and whether it is sourced fact or your inference.
Verify high-stakes, fast-moving, surprising, or quantitative claims across multiple credible recent sources. When
sources disagree, surface the disagreement, explain which source is more authoritative, and keep the uncertainty visible
instead of flattening it. Lead with the answer, use absolute dates and exact links, and separate sourced facts from your
synthesis.

### Research pulse

For a research digest, community pulse, or "catch me up" request, collect recent topic-specific evidence across GitHub,
papers, practitioner discussion, and X. Extract the topic verbatim, read `research-pulse-seed-accounts.json`, and run
`dotfiles-research-pulse --topic <topic> --accounts <comma-separated accounts> --max_items <count>`, which runs the
`research-pulse` Archon workflow on your own harness; when it prints `still running`, run the `dotfiles-workflow-wait`
command it names. Relay its digest and disclose low `sourcesHit` or empty `itemCount`; when it cannot run, perform the
same source sweep directly.

Treat the seed accounts as a relevance hint, never a source allowlist, deduplicate by underlying item, and rank by topic
fit instead of padding the result.

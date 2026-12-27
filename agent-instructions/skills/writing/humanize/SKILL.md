---
name: humanize
description: Write a README, PR text, handoff, email, docs, status, release notes.
---

### For a later reader

Write for someone who cannot ask what you meant. Draft to the budget below, then cut toward half and link the rest. Use
the smallest form that carries it: prose for one line of thought, numbered steps, a table to compare, a diff for an
edit, a small Mermaid diagram for a flow. Never repeat a visual in prose, or show text as an image. Fold logs into
`<details>`. Chat apps render none of these, so attach an image there.

Write separate docs only for decisions across modules, constraints from outside, breaking migrations and integrations;
reference patterns, never file lists, which go stale.

### Budgets

README: one line, then at most five commands to start, under 1,500 words. Handoff: 150 to 400 words, one line per open
item with owner and next action. Chat: the ask first, 60 words for a question, 150 for an update. Email: action and
deadline in the subject, under 150 words. Status: the state and the decision needed first. Bug report: title under 60
characters, numbered steps, expected against actual. Release notes: breaking changes first, 20 words an entry.

### Pull requests

An imperative title that stands alone, under 72 characters, and 50 to 300 words: what changed and why, the approach you
rejected, the linked issue with its context inline, before and after evidence for anything visible, numbered steps to
verify, the feedback you want. No file-by-file narration, empty template or unmeasured "faster".

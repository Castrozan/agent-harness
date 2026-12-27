---
name: instructions
description: Write SKILL.md, CLAUDE.md, AGENTS.md, agent briefs.
---

### What earns its tokens

Keep a sentence only if a capable model would act differently without it: silent traps, constraints the source hides,
the user's preferences, the reason behind a surprising choice. `--help`, the code and common knowledge already say the
rest.

### Format

`###` headings over prose with only inline code and links, 120 columns, at most six lines a paragraph. A skill is
`skills/<group>/<name>/SKILL.md`, with `references/` only for what most uses skip and `scripts/` for code whose `--help`
holds the commands. Its description loads into every session: a few trigger words, without a colon followed by a space,
which breaks the YAML.

### Subagent briefs

Give the goal, what you ruled out, constraints, paths, and a template naming the report's fields in order. Give a lookup
the exact command, an investigation the question.

### Refining a file with the user

Number its sentences continuously in one table per section: index, sentence verbatim, category (action, exception,
scope, wisdom, mixed) and the act it causes. Give counts, not a verdict, then change by number as the user says.

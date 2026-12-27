---
name: instructions
description: Write or trim a SKILL.md, CLAUDE.md, AGENTS.md or subagent brief.
---

### What earns its tokens

Keep a sentence only if a capable model would act differently without it: silent traps, constraints the source hides,
the user's preferences, the reason behind a surprising choice. Cut what `--help`, the code or common knowledge says, and
anything that goes stale. Add a "do not" only for a real trap, naming what goes wrong. Then test each section: would
behavior change without it, and would fewer words do?

### Format

`###` headings over prose with only inline code and links, 120 columns, at most six lines a paragraph. When you expect
output, give a template naming its fields in order.

A skill is `skills/<group>/<name>/SKILL.md`, with `references/` only for what most uses skip and `scripts/` for code
whose `--help` holds the exact commands. Its description loads into every session: at most 80 characters of the words
that should trigger it, without a colon followed by a space, which breaks the YAML. CLAUDE.md and AGENTS.md hold only
what every session below them needs.

### Subagent briefs

The agent knows nothing you know: give the goal, what you ruled out, constraints, paths, and the shape and length of its
report. Give a lookup the exact command, an investigation the question. "Based on your findings, fix it" means your own
analysis is unfinished.

### Refining a file with the user

Number its sentences continuously in one table per section: index, sentence verbatim, category (action, exception,
scope, wisdom, mixed) and the act it causes. Give counts, not a verdict. Then drop, rewrite or move by number as the
user says, first searching for whatever links to the sentence, and warning when a rule has no other home.

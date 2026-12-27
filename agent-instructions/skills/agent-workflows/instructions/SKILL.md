---
name: instructions
description: Write or edit any file that instructs an AI, such as SKILL.md, agent definitions, CLAUDE.md, AGENTS.md and subagent briefs.
---

### What earns its tokens

Keep a sentence only if a capable model would act differently without it: traps that fail silently, constraints the source
does not show, the user's preferences, reasons behind a surprising choice. Cut what `--help`, the code or common knowledge
says. State intent and patterns, not copies of paths, syntax or numbers that will change; a stale instruction is worse
than none. Add a "do not" only for a concrete trap code cannot prevent, naming what goes wrong.

After writing, test every section: would behavior change without it, and could fewer words do the same?

### Format

Write `###` headings with unique anchors over prose, using only inline code and inline links: no lists, tables, bold or
fences. Wrap at 120 characters, at most six lines per paragraph, 20 per section and 150 per file. Write steps inline as
"1) text; 2) text". Resolve links from the containing file. Give any output you expect from an agent a template naming its
fields in order.

### Skills

Skills live at `skills/<group>/<name>/SKILL.md`, optional chapters in `references/`, code in `scripts/`. Every description
loads into every session: at most 130 characters, saying what it does and the words that should trigger it, without a
colon followed by a space, which breaks the YAML. Put exact commands in the script's `--help`. Split out a chapter only
when most uses do not need it.

### CLAUDE.md and AGENTS.md

These load into every session below them. Hold only policy and local facts every session needs, stated so they survive a
rewrite of the code; route the rest to a skill.

### Subagent briefs

The agent knows nothing you know. Give it the goal, what you ruled out, constraints, paths, the skills to load and the
shape and length of its report. Hand a lookup the exact command, an investigation the question. Never delegate the
understanding: "based on your findings, fix it" means your analysis is unfinished.

### Refining with the user

To refine an existing file together, read [refine](references/refine.md).

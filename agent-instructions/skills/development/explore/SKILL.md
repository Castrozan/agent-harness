---
name: explore
description: Search a repo widely for code, callers and wiring. Not Git history.
---

### Three cycles

One, fire several differently worded searches at once and collect only paths: the identifier, its human synonym, the
error or log string, the config key. Two, read the survivors and follow imports, callers and names. Three, search for
what the first two implied: the missing caller, the test, the config that wires it. Stop when a cycle finds nothing new.
For when or why something changed, load `coding`.

### Answer

Answer the question with `file_path:line_number` citations, never dumps. Say what you could not find and which searches
say so: unfound is not absent until every wording fails.

---
name: explore
description: Search a repo widely for code, callers and wiring. Not Git history.
---

### Three cycles

Fire several differently worded searches at once and collect only paths; read the survivors and follow callers, imports
and names; then search for what those implied, such as the missing caller, the test or the config. Stop when a cycle
finds nothing new. For when or why something changed, load `coding`.

Answer with `file_path:line_number` citations, never dumps, and say which searches back anything you call absent.

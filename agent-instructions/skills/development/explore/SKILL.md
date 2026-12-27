---
name: explore
description: Search a repo widely for code, callers and wiring. Not Git history.
---

### Three cycles

Fire several differently worded searches at once and collect only paths; read the survivors and follow callers and
imports; then search for what those implied, such as the missing caller, the test or the config. Stop when a cycle finds
nothing new. Say which searches back anything you call absent. For when or why something changed, load `coding`.

---
name: memory-system
description: Recall past agent sessions, documented facts and Lucas's preferences, or record a lesson after a verified fix. Use for "what did we decide", earlier work or repeated mistakes.
---

### Recall

Use `memory-system` instead of searching raw transcripts by hand. Treat results as leads: open the named file or read
the session before relying on one, and prefer the newest when they conflict. A tool that failed appears as
`unavailable`, which never means nothing was found.

### Lessons

After fixing a trap that a competent agent would not see in the code, propose one lesson whose check is a command that
passes only while the fix holds. A check that always passes silently defeats the gate.

Approve a lesson only after the user said yes to that lesson, quoting their exact words. Approval commits the owner
file, so name the source file in its repository, never a deployed copy.

---
name: architecture
description: Draw or design how something is built, connected or behaves. Use for diagrams, "how does X work", structure and boundary choices.
---

### Drawing

To show how an existing system is built, connected or works, read
[drawing rules](references/application-diagram.md) before exploring, and answer with the printed output of a script shaped
like [building](assets/building.py) for structure or [timeline](assets/timeline.py) for what happens over time. Hand-typed
boxes, Mermaid, file trees and module maps are wrong answers there. Otherwise draw only when it decides an argument, in the
message or plan; a committed diagram goes stale.

### Designing

Decide first where state lives, who may write it, and what happens on partial failure, retry and reordering; deciding them
after callers exist means rewriting the callers. Then settle what runs where, what it needs at boot, what happens on
restart, how it is observed and how it rolls back.

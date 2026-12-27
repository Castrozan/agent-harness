---
name: architecture
description: Draw or design how something is built, connected or behaves.
---

### Explaining

To show how an existing system is built or works, read [drawing](references/application-diagram.md) before exploring and
answer with the output of its drawing script. Hand-typed boxes, Mermaid, file trees and module maps are wrong answers.

### Designing

Decide first where state lives, who may write it, and what happens on partial failure, retry and reordering: changing
those later means rewriting callers. Then settle what runs where, what it needs at boot, how it is observed and how it
rolls back. Draw only what decides an argument, in the message: a committed diagram goes stale.

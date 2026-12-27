---
name: architecture
description: Draw how something works; decide structure and boundaries.
---

### Explaining

To show how an existing system is built or works, read [drawing](references/application-diagram.md) before exploring and
answer with its script's output. Hand-typed boxes, Mermaid, file trees and module maps are wrong answers.

### Designing

Settle where state lives and who may write it, partial failure, retry and reordering, then what runs where, how it is
observed and rolls back. Draw only what decides an argument, in the message. Pipelines of agents belong to
`process-design`.

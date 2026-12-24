---
name: architecture
description: Show, draw or explain how an application is built, or decide boundaries, dependency direction and deployment shape. Use for an app's architecture, choosing a structure, moving a boundary, or reviewing a design.
---

### Decide state and failure before the happy path

Say where state lives, who is allowed to write it, and what the system does on partial failure before designing the
success case. Idempotency, retry semantics and ordering guarantees are design decisions; deciding them after the callers
exist means rewriting the callers.

### Diagram on request or to settle something

When asked to show how an existing application or part of it is built or works, open both the
[drawing rules](references/application-diagram.md) and the [template](assets/application-diagram.txt) before exploring
the code. Answer with the template filled in; a Mermaid chart or a map of modules is the wrong answer.

Otherwise draw only when it decides an argument: a sequence diagram for ordering and failure across components, a
component or class diagram for dependency direction, a state diagram for a lifecycle with illegal transitions. Draw it
in the message or the plan. A committed diagram goes stale and then lies.

### Deployment is part of the design

Decide what runs where, what it needs at boot, what happens on restart, how it is observed and how it rolls back. A
design that cannot be deployed or reverted is unfinished, and infrastructure discovered after the code is written
reshapes the code.

### Core coding authority

Core [design](../../../core-rules/core.md#design) and [coding](../../../core-rules/core.md#coding) own the persistent
defaults. Use this skill to settle structural ownership, state, failure, deployment, and boundary decisions;
let repository instructions own module layout, scripting language, and local conventions.

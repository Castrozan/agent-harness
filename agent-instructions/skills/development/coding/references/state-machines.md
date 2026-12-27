---
name: state-machines
---

### What counts

An implicit state machine moves through distinct phases whose legal transitions no code models. Look for boolean flag
combinations, nullable fields used as markers, mode strings, ordering between callbacks, timers or async tasks implying
a phase, retries, marker files, runtime state on disk, and conditions spread across functions that together decide the
phase.

### Audit read-only

Find every flag, field, file, pending await and unit status the behavior reads. Name the phases, including value
combinations no code models. Cross every phase with every event and treat each cell without a rule as a suspect. Trace
real commands or events into each suspect cell with `path:line` evidence, reproduce it against the real module in a
scratch harness, and drop what you cannot trace.

Check: an async completion landing after a newer request, a counter or marker file outliving its process, shared cursors
or locks assuming one consumer, two-step transitions that fail halfway into the worse state, optional devices
invalidating mandatory state, readiness checks blocked by stale failures of unused units, and expensive predicates
re-run on every poll.

### Report

Per machine, in risk order: name, purpose, where its state lives by `path:line`, its states and transitions as a small
table or `stateDiagram-v2`, each illegal state with its triggering sequence marked reproduced or traced, whether making
it explicit deletes code or removes a bug class and what it touches. Say plainly when a machine is fine as it is, and end
with the number found.

### Explicit design

Give each machine four parts in the module that owns it: a phase type (enum or frozen strings, never flags or nullable
markers); one observe function deriving the phase; a pure literal transition table read by one decide function; and an
apply step running the decided effect with no phase checks of its own. Fill every table cell, keyed by phase then
command or event. Async work carries a request generation so stale completions drop themselves. Order every two-step
effect so a halfway failure lands in the benign state.

Standing rule: in Castrozan repositories never add or restore tests, checks or CI to cover a machine; verify with a
scratch harness instead.

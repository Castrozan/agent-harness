### Audit read-only

An implicit machine moves through phases whose legal transitions no code models: flag combinations, nullable markers,
mode strings, callback order, marker files, unit status. List everything the behavior reads, name the phases, cross
every phase with every event, and treat each cell without a rule as a suspect. Reproduce it against the real module in a
scratch harness with `path:line` evidence, and drop what you cannot trace.

Look for a completion landing after a newer request, a marker outliving its process, a cursor assuming one consumer, a
two-step effect failing halfway into the worse state, and a readiness check blocked by a stale failure.

Report each machine by risk: where its state lives, its transitions as a table or `stateDiagram-v2`, and each illegal
state as reproduced or traced. Say plainly when a machine is fine.

### Explicit design

Give the owning module four parts: a phase type, one function that derives the phase, a pure literal transition table
with every cell filled, and an apply step with no phase checks. Async work carries a request generation so stale
completions drop themselves. Order each two-step effect so a halfway failure lands in the benign state.

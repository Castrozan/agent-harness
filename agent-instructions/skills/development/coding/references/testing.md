### Core verification authority

Core [completion](../../../../core-rules/core.md#completion) owns when a test is worth adding, and core
[coding](../../../../core-rules/core.md#coding) owns causal reproduction and the testable contract. This chapter owns
focused-before-broad execution order and flaky-failure diagnosis. Use it for the bounded testing procedure;
repository-local instructions may add stronger gates.

### Before changes

Make a reproducer traverse the same causal path as the reported behavior; one that merely resembles the symptom cannot
distinguish the diagnosis. Read the relevant existing tests and use the narrowest probe that can distinguish the favored
explanation from plausible alternatives.

### Coverage

When a test is worth adding, aim it at the boundary the change exposes that would cost most to break: an empty,
malformed, duplicate, repeated, concurrent or failure input, or a caller of a changed public signature.

Check a small finite input space exhaustively in one test, not by examples or sampling. Delete a hand-written case only
while a deterministic check or pinned example still runs it; a generator may never draw it.

### Execution

Run the focused reproducer first, then the relevant build, static checks, integration tests, runtime probes, or broader
gate in the order that gives useful failure locality. Treat contradictory runtime evidence as stronger than a green test
that modeled the wrong behavior. Diagnose flaky or state-dependent failures instead of rerunning until green, fix
failures caused by the change, and rerun the evidence that originally failed.

### Repository gates

Follow the repository's own instructions for full-suite, CI, deployment, and live-runtime gates. Keep those mechanics in
the repository that owns them rather than copying them into this generic procedure.

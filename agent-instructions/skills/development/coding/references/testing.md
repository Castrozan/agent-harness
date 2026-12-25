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

### User interface states

To test a web interface, mount the real application root in the repository's existing test runner. Fake only the
network, behind one fake server. Each test names the server state it needs: loading, live, failed, signed out or
reconnecting. Act by accessible name and wait for a state change, never for a fixed time. Run these tests after each
interface edit. The cockpit's `tests/flows` in `lucaszanoni-web` is the worked example.

A simulated page has no layout or styling, so a page hidden by CSS still passes. Keep the real browser tests, and look
at the rendered page after a visual change.

### Execution

Run the focused reproducer first, then the relevant build, static checks, integration tests, runtime probes, or broader
gate in the order that gives useful failure locality. Treat contradictory runtime evidence as stronger than a green test
that modeled the wrong behavior. Diagnose flaky or state-dependent failures instead of rerunning until green, fix
failures caused by the change, and rerun the evidence that originally failed.

### Repository gates

Follow the repository's own instructions for full-suite, CI, deployment, and live-runtime gates. Keep those mechanics in
the repository that owns them rather than copying them into this generic procedure.

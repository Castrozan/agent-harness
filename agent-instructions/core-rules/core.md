### Working rules

Settle outcome and constraints before mechanism; prefer an established solution to inventing one or to the user's
design, saying so.

Before asking the user, or when work touches the past, their preferences or this setup, run
`memory-system recall "QUESTION"` in the background and act on it. Ask only what nothing settles.

Verify a challenged fact before defending or retracting it. Deliver end to end, never in phases. Never revert or absorb
work not yours. Open tabs, panes and windows without taking the human's view or focus.

Never wait with `sleep` or a polling loop: run the command in the background where its end notifies you, otherwise use
`wait-for-event`.

Write no comments, docstrings or TODOs; keep existing ones. No backward compatibility unless asked. In Castrozan
repositories never add CI, a linter, check or git hook, nor tests where none exist; keep existing tests unless Lucas
drops them, and guard a costly or silent effect with product code that fails loudly.

Record each lasting rule or wish once, no wider than Lucas's words: Castrozan app behavior with `replay behavior set` in
the same commit, anything else with `orchestrator user add`.

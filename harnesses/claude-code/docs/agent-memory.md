# Agent memory

There is no memory subsystem. A fact is filed against whatever already owns its subject, and that owner's loading
semantics do the tiering. `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` stays set in `settings/environment-variables.nix`:
without it Claude Code recreates working-directory-keyed stores and an always-on per-fact index.

## Where a fact goes

A behavioral rule ("always do X", "never do Y") goes to `agent-instructions/core-rules/core.md`, the reviewed always-on
tier. A fact about a system goes to a `knowledge.md` beside the `SKILL.md` that owns it, usually under `references/`; the
skill description is the router line and the body loads only when the session touches the domain. A fact about a
repository goes to that repository's `CLAUDE.md` or `AGENTS.md`. The fleet's facts live in `harnesses/clawde/knowledge.md`.
A work-sensitive fact goes to `private-configuration`.

Skills outside the curated machine tier are reached through the `all-skills` index, which points at their full directory,
so a filed `knowledge.md` is reachable from any repository (see `session-context-loading.md`). A new skill directory
ships once committed and rebuilt; no registry edit is needed.

## Knowledge is not work state

Knowledge is slow-changing, cross-session and safe to broadcast. Work state is fast-changing, scoped to one task and
poison to broadcast: injected into another session it reads as that session's current task. Work state lives in
`HEARTBEAT.md` (quick tasks) and `.deep-work/*/PLAN.md` (long ones). Never file anything dated, in-flight or likely to be
false next week as knowledge.

## Write contract

Record a fact only if a competent agent would not re-derive it from the code in five minutes: traps that leave no trace
in the source, such as AMFI killing a running binary after a store swap, a locale-dependent window-title separator, or a
tool that silently skips symlinked files. One fact per entry, two to five lines, naming the observable symptom and the
invariant behind it. No line numbers, no dates unless the fact is time-bounded, no wikilink graph. An entry is an
observation, never a rule; if it starts prescribing, it belongs in `core.md`. Verify any named file, function or flag
against the tree before acting on it.

Capture is not separate from filing. A fact goes to its owner in the change that taught it, or it is not recorded.
Deferring to an untracked per-machine inbox rebuilds the unreviewed, unversioned store this design replaced.

## Search

The [memory-system](https://github.com/Castrozan/memory-system) app searches the owner files and owns past sessions,
standing directives, lessons and outdated facts. A fact still lives only in its owner file.

Measured and rejected: a per-fact always-on index (grows with the corpus and drifts from pointer to payload), a hook that
injects recalled files on tool events, cwd-keyed stores, cross-agent store symlinks, a dedicated write CLI, an always-on
LLM memory daemon (answered 11% of frozen questions against 74% for grep over owner files), and a knowledge-graph store
(a hosted extraction call per item and confident invention on near-miss questions). QMD hybrid search matched grep within
noise at this corpus size and helps only at several times it, as a second search tool called with typed `lex`, `vec` and
`hyde` lines and `--no-rerank`; its default query expansion and reranking need about 5 GB and 11 to 15 seconds.

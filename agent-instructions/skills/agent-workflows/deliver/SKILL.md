---
name: deliver
description: Drive a large software goal end to end: investigate, design the build, write a goal prompt, execute. Also one-line cron goal prompts.
---

### Scope

Use this when the goal is large and multi-step enough that the right first move is to design a build process: a feature
program, a migration, remediating many findings. For a one-off task just do it. The deliverable is working software with
value banked at every step, never a plan that defers all value to a big-bang finish.

### Plan from evidence

Read the authoritative material, map the system and verify the brief against reality before trusting it. Keep the
design provisional and revise it when implementation changes the model. Derive steps from this goal, never a template:
build the regression net risky paths need, slice vertically by dependency and risk, name the invariants and the
irreversible or owner-only decisions, and define done per increment. When the process spans several agents or parallel
phases, load `process-design` first.

### Goal prompt and launch

Persist the plan to a durable tracker, a deep-work workspace or the repository's equivalent, and keep it the single
source of live state. Then write one self-contained launch brief per the goal prompt rules below that points at the
tracker instead of restating it.

Launching is human only: `/goal` is reserved for the human and the agent never invokes it, directly or through any
tool. Finish the goal prompt and tracker, hand the human the brief, and stop. Execution resumes after a human launches it.

### Execute and prove

Run each slice through one evidence loop: the smallest failing reproducer or testable contract, the smallest reversible
diff, verification of the evidence that decided it, one cohesive commit, a tracker update. Parallelize only independent
breadth. Verify as close to the real app, UI or end-to-end path as the change needs. Never report done from an agent's
self-report or a summary; inspect the artifact and observed behavior. Surface owner-only or irreversible decisions
before crossing them.

### Goal prompts

A cron, routine, remote-trigger or headless run receives one string and no follow-up turn, so the prompt is the whole
brief. Make it one physical line: no newlines, markdown or fences, because many fields silently truncate at a line
break. Keep it under 3500 characters; the field rejects past 4000. When over, cut context the agent can rediscover at
runtime before the goal or success criteria.

Join uppercase labeled segments with a period, in this order and dropping any that adds nothing: ROLE, OBJECTIVE,
CONTEXT, APPROACH, CONSTRAINTS, SUCCESS, OUTPUT. OBJECTIVE is one imperative sentence, one goal per prompt. CONTEXT holds
only what the agent cannot discover: identifiers, paths, accounts, prior decisions. SUCCESS is an observable condition the
work satisfies, not a verdict.

State the goal, never its answer. Directing the approach is fine ("compare X against Y on latency and cost"); biasing the
outcome is not ("confirm X is faster"). The prompt runs unattended and repeatedly with zero memory of this conversation, so
prefer "today" or "the latest run" over hardcoded dates, and resolve every referent from the prompt or a runtime lookup.
Deliver it as a single fenced block, then state the character count; the content stays one line inside the fence.

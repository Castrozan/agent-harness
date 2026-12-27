---
name: deliver
description: Plan and prove a large software goal; write goal and cron prompts.
---

### Plan

For work of many steps only. Check the brief against the code, then derive the steps from this goal: cover risky paths
first, slice vertically, and name the invariants and the decisions that are irreversible or the owner's. Each increment
works on its own. Keep one tracker, in `deep-work` or the repository's own. For several agents, load `process-design`.

`/goal` is typed by the human only. Hand over the prompt and the tracker, then stop.

### Execute

For each slice: the smallest failing reproduction, the smallest reversible change, evidence as close to the real app as
the change allows, one commit, a tracker update. Judge the artifact, never an agent's report of it.

### Goal prompts

A goal, cron or headless run gets one string and no follow-up, so the prompt is the whole brief. Write one physical
line, without markdown, under 3500 characters: many fields cut at a newline and reject past 4000. Join labelled segments
in order, dropping empty ones: ROLE, OBJECTIVE, CONTEXT, APPROACH, CONSTRAINTS, SUCCESS, OUTPUT.

State one goal without hinting at the outcome, only context the agent cannot discover, and success as an observable
condition. It may run repeatedly with no memory, so write "the latest run", never a date. Deliver it in one fence with
its character count outside.

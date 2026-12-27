---
name: process-design
description: Co-design multi-step, multi-agent processes with the human: compose blocks, draw, redraw, then dry run.
---

### Scope

Use this when work needs several agents, strategies or phases whose order, parallelism, verification or failure
handling are not obvious: a fan-out investigation, a migration, a recurring pipeline, a review swarm. The output is a
design, never an execution: a diagram, one contract per node, and a record of each decided fork. When one agent can
finish the task in one pass, say so and stop.

### Co-design loop

Run it with the human. They frame the goal. You propose the smallest composition of blocks that fits, naming the
nearest alternative and why it lost, and draw it. They reframe, you change the blocks and redraw the whole diagram
every round, not only at the end. Finish with the final drawing, every block's contract, and a suggested dry run before
the first real action. Ask one question at a time, only about forks that evidence cannot settle.

### Argue it down first

Climb only as far as evidence forces: a deterministic script, one model call, one agent with tools, a fixed workflow,
then several agents. Several agents win on decomposable breadth and lose on sequential, tightly coupled or tool-heavy
work. Run `dotfiles-workflows` first; an installed workflow that fits beats composing a new one.

### Blocks

Agents: solo loop, main and helpers, delegator, orchestrator, scouts, reviewers, peer session, planner, router, voting,
consultant. Hands: skill and script, workflow script, MCP server. Eyes: main short loop, monitor subagents, script
monitor, scheduled wakeup, tracing. Controls: verifier, budget, human gate, guardrail hook, sandbox, canary and waves,
dry run, eval gate. Memory: tracker, context handoff, durable checkpoint, task board, worktree. Edges: trigger, report.

### Contracts

Every agent node gets objective, inputs, output shape, allowed capabilities, effort budget and stop condition. Every
node and loop gets a failure path and a checkpoint, every join a completion rule, every fan-out a count and ceiling, and
every watcher its signal, noise baseline, thresholds, cadence and exit. A node missing any of these is incomplete.

### Handoff

Script workflows go to the workflow authoring skill, cross-session peers to `orchestrate`, autonomous runs to `deliver`.
Keep the diagram beside the executable form and compare what ran against it after each run. When the process already
ran by hand, draw the as-run diagram from its transcript first, so each divergence names a failure the design prevents.

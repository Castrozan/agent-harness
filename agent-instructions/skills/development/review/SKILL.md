---
name: review
description: Review code, configurations, AI instructions, or completed work for actionable defects, regressions, security risks, and compliance gaps. Use when inspecting a diff, auditing an instruction surface, or verifying delivery.
---

### Review

Review the change through each lens on its own, as deeply as you can: intent, behavior when run, failure, ripple on
everything around it, trust, proof, fit, value to the person it serves, and this project's own rules.

Never edit the work. Try to refute each finding, then report every one that survives: P0 to P3, file and line, trigger,
consequence, fix. End with whether the goal is met.

### Who reviews

Review is optional: ask for one when a wrong change would be costly or hard to undo, or when the user asks. An agent
never reviews its own work. Hand it to two `quality-assurance` subagents at once, each with the goal, the constraints
and the artifact, never to a new agent session. Merge their findings, each problem once. Stop after two rounds and
report what stays open.

### Chapters

Read [dotfiles change](references/dotfiles-change.md) before a dotfiles push, [compliance](references/compliance.md) for
end-of-turn policy checks, [authoring](references/authoring.md) for AI instruction surfaces, and
[skill routing](references/skill-routing.md) when a skill is not reached.

### Core authority

Core [evidence](../../../../core-rules/core.md#evidence), [completion](../../../../core-rules/core.md#completion), and
[coding](../../../../core-rules/core.md#coding) own persistent judgment, verification, and code-quality defaults;
`SKILL.md` owns the lenses, finding contract, severity, and verdict. This file owns only the bounded dotfiles
pre-push review procedure.

### Mandate

[Who reviews](../SKILL.md#who-reviews) decides whether a change gets a review and who gives it. The reviewer reads the
change after it is committed and before it is pushed, launches no workflow, and stays read-only.

### Procedure

Review exactly the commits the task added: 1) recover the intended outcome, the constraints, and the behavior that must
not change before reading any diff; 2) identify the exact task commit range and the absolute repository root, anchoring
every later command at that root against sibling checkouts; 3) read one whole-range diff plus its stat, excluding shared
working-tree state and unrelated commits;

4\) inspect changed lines, callers, tests, and deployment edges through every lens in `SKILL.md`, taking this project's
own rules to include Nix, instructions, and exposure of private data; 5) trace each changed path through realistic
inputs, failure states, ordering, resource use, security boundaries, and downstream consumers; 6) prove or discard every
candidate with file-and-line evidence before reporting it;

7\) compare delivery to every user requirement and to the behavior that must stay unchanged; 8) report findings under
the parent skill contract or `No findings.`, naming the range, files, and lenses reviewed and closing with a verdict on
whether the goal is achieved.

### Follow up

The author fixes confirmed findings in cohesive follow-up commits, and a second round covers only those; never amend the
reviewed commit, because peers may already have built on it.

### Adaptive implementation delivery process

Apply core [delegation](core.md#delegation) to choose the lightest safe execution shape, then map it to these
Claude-specific tiers. Direct answers touch no file and spawn no agent but scouts. Patch changes one or two files
alone. Guided changes a handful. Orchestrated is five or more files, or any auth, data, or public-interface change at
any file count. Guided and orchestrated work spawns as many agents as its independent parts need.

Scouts are read-only `explore` agents. Send them in parallel when an answer needs a sweep across many files, areas, or
submodules, and make one or two targeted reads yourself.

Never escalate because a task sounds important, and lower a delegate's effort before lowering its model.

Risk outranks the file count, so a two-file auth change is orchestrated. A user request for `AIDP patch` or the lightest
safe AIDP mode overrides the mapping.

### Mid task asks

Classify before acting. refine: do it. separate: its own task after this one. expand: finish the agreed scope, then name
it. conflict: stop and ask.

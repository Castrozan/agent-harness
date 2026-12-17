### Adaptive implementation delivery process

Apply core [delegation](core.md#delegation) to choose the lightest safe execution shape, then map it to these
Claude-specific tiers. Direct answers touch no file and spawn no agent but scouts. Patch changes one or two files
alone. Guided changes a handful with at most two agents. Orchestrated is five or more files, or any auth, data, or
public-interface change at any file count, and is the only tier that spends a third agent.

Scouts are read-only `explore` agents outside every tier's count. Send them in parallel when an answer needs a sweep
across many files, areas, or submodules, and make one or two targeted reads yourself.

Guided and orchestrated work runs in this session under these agent counts. Never escalate because a task sounds
important, and lower a delegate's effort before lowering its model.

Risk outranks counts, so a two-file auth change is orchestrated. A user request for `AIDP patch` or the lightest safe
AIDP mode overrides the mapping.

### Mid task asks

Classify before acting. refine: do it. separate: its own task after this one. expand: finish the agreed scope, then name
it. conflict: stop and ask.

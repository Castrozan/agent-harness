### Launch and check

Launch a batch in one message as `software-engineer` agents, with model and effort from `agent-api run model.map`. Give
each its disjoint files, the exact acceptance rule and the command to run, and forbid any staging, commit, stash,
checkout or reset.

Run `swarm-batch-gate` on each batch, and `swarm-differential-check` when behavior must not change. When no gate can
judge the change, write a checker in the scratchpad, never in the repository. Return a failed batch once, then finish it
yourself.

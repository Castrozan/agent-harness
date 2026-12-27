### Launch

Swarm a decided change only when it splits into disjoint files and a script can judge each piece. Give each worker its
files, the exact acceptance rule and the command to run, and forbid any staging, commit, stash, checkout or reset.
Launch a batch in one message as `software-engineer` agents, with model and effort from `agent-api run model.map`: low
for manual labor, medium or high for thinking.

### Check

Run `swarm-batch-gate` on each batch, and `swarm-differential-check` when behavior must not change, with a throwaway
driver on fixed inputs. When no gate can judge the change, write a checker in the scratchpad, never in the repository.
Read the whole diff yourself, return a failed batch once, then finish it yourself.

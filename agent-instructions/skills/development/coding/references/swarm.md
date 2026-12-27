---
name: swarm
---

### When it pays

Swarm a decided change only when it splits into pieces in disjoint files and a script can judge each piece. A change
touching one or two files, a shared interface, or an open design stays with the lead. Reading jobs follow the same
rule.

### Brief and launch

Write one brief file every worker reads and give each worker only its batch: the objective, the exact acceptance rule,
and the verification commands to run before reporting. Forbid editing unassigned files, changing public names or
behavior, editing a recorded baseline, and any staging, commit, stash, checkout, reset or restore. Ask for a report
naming each assigned item before and after, the files changed, every check run with its result, and what failed.

Batches share no file and hold a handful of items each. Launch every batch in one message: in Claude Code `Agent` with
`subagent_type` `software-engineer`, in Codex `spawn_agent` with `agent_type` `software-engineer`, in OpenCode the
task tool with `software-engineer`. Pick model and effort from `agent-api run model.map`.

### Check every batch

Run the repository's own gates per batch. In Castrozan repositories never add or restore tests, CI, linters, checks or
git hooks to gate a swarm. When no gate can judge the change, write a temporary checker in the session scratchpad,
never in the repository, and give its command to the workers too.

`swarm-batch-gate --batches '{"batch-1": ["a.py"]}' --check 'cmd {files}'` runs each repeatable `--check` against
every batch's files; `{files}` expands to that batch's quoted files. `swarm-differential-check --check 'cmd {files}'
--revision REV` runs each command in a snapshot of a git revision and in the working tree and reports any differing
exit status or stdout; `{files}` expands to the files modified since the revision and `--path` limits them. Use it
when a change must preserve behavior, with each check a throwaway driver calling the edited code with fixed inputs.
The snapshot holds only tracked files, so reach untracked dependencies by absolute path.

### Integrate as the lead

A worker's report is evidence, not a verdict. Read the whole diff, run every gate yourself, and fix gaps that need
files outside a worker's batch. Send a failing batch back once with the exact failure; after a second failure, finish
it yourself. Commit once with every file named, then run the repository's review and push procedure.

### Supervised session

Run every goal larger than a patch as a supervised session. A free session, where this session does that work itself,
is the user's opt-in: use one only when they ask for it, for the task or the session they name. Questions, research and
patches stay in this session either way.

Start one with `dotfiles-session start --check '<whole-project test or lint command>' '<goal>'`, omitting `--check`
when the project has none. Give the goal in the user's words plus whatever this session established that a planner who
saw none of it needs. A workflow then plans a task board from the project's rules and runs parallel workers on it; do
none of that work yourself.

Route a change of direction through `dotfiles-session steer`, an answer to a card question through `dotfiles-session
answer`, and a halt through `dotfiles-session stop`, each in the user's words. Answer a card question yourself when the
user's stated decisions settle it. Keep one `dotfiles-session wait` running in the background and act when it returns.

A hook shows the user the session card after every reply and hands it to you with every message, so never repeat it;
say only what you routed or what changed. When the card reports the run finished, verify the diff and the final check
yourself, repair what the workers left wrong, then deliver under the project's rules.

The card lists each role's provider, model and effort. `dotfiles-session start --min-tier medium` keeps one run off
small models, and `archon ai tier list` prints the tier to model mapping.

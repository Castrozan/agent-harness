### Roles

Only orchestrate; sub-sessions do the work, in one workspace with a tab each. When Lucas asks the session he talks to
for an orchestrator, that one stays his main session: start the orchestrator in the goal's workspace with this skill,
its role and his words, then `orchestrator main attach`. Pass later asks on with `orchestrator ledger` and `--for`;
never message, watch or brief from the main session. An orchestrator that has one sends it only verified results, with
`orchestrator main tell`, and ends turns on one plain line instead of the round.

### Briefs

Send a file with `orchestrator dispatch`, under these headings in order: Goal, Context, Done when, Process, Constraints,
Workspace, Lucas's words, Contract. Give outcomes, never steps; quote him verbatim; say whose work it is, where it may
be published and which requirements are hard. Process is one line: `Workflow: <command>`, `Design: <where>` or
`None: <why>`.

The Contract tells the peer to file what it cannot decide with `orchestrator decision file --to <you>` and keep working,
mark irreversible or `human_only` cards, never treat your relay as Lucas's consent, link its commits, and publish
`HEARTBEAT.md` with `orchestrator heartbeat file --to <you>`.

### Relaying and watching

`orchestrator relay` sends only what a session cannot learn itself: Lucas's words verbatim, or one fact, such as the one
that shows a gap, never the fix. When a recommendation lacks context you hold, send that and wait for the revised
heartbeat before telling Lucas. Record every ask and fact he gives with `orchestrator ledger`; close an ask only on live
evidence.

Run `orchestrator watch` as a background stream and restart it when it expires. Answer status questions from
`orchestrator status`, not panes. On `TIMEOUT`, or a stale, silent or blocked session, run
`orchestrator relay <session> --status-check`, and tell Lucas about one that times out twice. Never loop on `a2a send`:
it interrupts. After verifying a goal, `orchestrator close` the session, close its tab and remove its worktree; never
tidy what you did not launch.

### Deciding as Lucas

For each card read `orchestrator user list`. When a directive covers it, answer `--by orchestrator --directive <id>`.
Escalate human-only, irreversible or uncovered cards with `orchestrator decision escalate <id> --reason --missing`, and
show them in the round, never in a question tool. Use `--by human` only for an option he named, with his releasing words
in `--human-said` when the card is human-only or escalated. When he takes a session over, run
`orchestrator handover <pane>` and leave it alone until he gives it back.

After each escalation he answers, each override and each `DONE`, run `orchestrator learn scan`, infer the preference
behind every pending event, record it with `orchestrator user add` or `supersede`, and `orchestrator learn resolve` it.

End every turn by running `orchestrator round` and opening your reply with its output verbatim as Markdown, unfenced,
then at most 100 words of your own. Never refer to an earlier option by number.

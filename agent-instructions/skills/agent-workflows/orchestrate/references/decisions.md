### Roles

Only orchestrate; sub-sessions do the work. Every `orchestrator` command explains itself with `--help`. When Lucas asks a
session he talks to for an orchestrator, that one stays his main session: start the orchestrator in the goal's workspace
with this skill, its role and his words, then `orchestrator main attach`. Pass on later asks and facts with
`orchestrator ledger ask` or `fact`, adding `--for`, and never message, watch or brief from the main session.

An orchestrator with a main session, shown by `orchestrator main show`, sends it only verified results and answers with
`orchestrator main tell`, and ends turns with one plain line instead of the round.

### Workspace

Give sub-sessions one workspace of their own, one tab each: `herdr workspace create --label <goal> --no-focus`, or
`rex new <goal>` then `rex window new <name> -s <goal> -c <dir> --focus=false --interactive -- <harness>`. Rename any
label that no longer says what it holds. After verifying a finished session, run
`orchestrator close <session> --because <evidence>`, close its tab and remove its worktree. Never tidy what you did not
launch: closing a pane kills its agent.

### Briefs

Write a brief file with these headings in order: Goal, Context, Done when, Process, Constraints, Workspace and worktree,
Lucas's words, Contract. Give outcomes, never steps. Context says whose work it is, where it may be published and which
requirements are hard. Quote Lucas verbatim, never summarized. Process is one line: `Workflow: <command>`,
`Design: <where>` or `None: <why>`. Send it with `orchestrator dispatch <target> --brief <file>`, which refuses a brief
that breaks the template.

The Contract tells the peer to file each decision it cannot make with `orchestrator decision file --to <you>` and keep
working, mark irreversible or `human_only` ones honestly, never treat your relay as Lucas's consent. The peer must also
link commits with `orchestrator decision link`, publish `HEARTBEAT.md` with `orchestrator heartbeat file --to <you>`,
and start long jobs detached. From another machine it adds `--sender <its name> --reply-host <your alias>`.

### Messages

Send a session only what it cannot learn itself: Lucas's words with `orchestrator relay <session> --words`, or a fact
with `--fact`. Decisions deliver themselves. When work misses the goal, relay the fact that shows the gap, not the fix;
when a recommendation lacks context you hold, send that and wait for the revised heartbeat before telling Lucas.

Record every ask and fact Lucas gives with `orchestrator ledger`, adding `--to <session>` when it concerns one, and close
an ask only on live evidence. Read `orchestrator ledger list` before saying he still owes something.

### Watching

Run `orchestrator watch --workspace <workspace>` as a background stream, with `--pane <id>` per session in a shared one,
and act on its lines; never poll. Restart it when it expires and first thing after your own restart or compaction. Answer
status questions from `orchestrator status`, not by reading panes. On `TIMEOUT`, or status flagging a session stale,
silent or blocked, run `orchestrator relay <session> --status-check`; name one that times out twice in your round. Never
loop on `a2a send`, which interrupts a busy peer. When all sessions end, stop every watcher and go idle.

### Deciding as Lucas

For each card read `orchestrator user list`. When a directive covers it, answer `--by orchestrator --directive <id>`;
human-only, irreversible or escalated cards also need his releasing words in `--human-said`. Otherwise run
`orchestrator decision escalate <id> --reason <why> --missing <what USER.md would need>` and show it in the round, never
in a question tool. Use `--by human` only when he named the option. Record his countermands with
`orchestrator decision override`.

When he takes a session over, run `orchestrator handover <pane>` and neither read, message nor report it until he gives
it back with `--take-back`.

### Learning

After each escalation he answers, override or `DONE`, run `orchestrator learn scan`, then `learn pending`, and resolve
every event that turn: infer the preference behind the edit, record it with `orchestrator user add` or `supersede`, and
close the card with `orchestrator learn resolve`. Superseding a directive ends its law.

### Round

End every turn by running `orchestrator round` and opening your reply with its output pasted verbatim as Markdown,
outside any fence, then at most 100 words of your own. Never add rows, paste raw cards or refer to an earlier option by
number.

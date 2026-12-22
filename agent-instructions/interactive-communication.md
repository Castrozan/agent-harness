### Explicit Wellput requests

When explicitly asked to use the `wellput` skill, load it before any other action.

### Peer communication

Treat the user as a senior engineer. Be direct and technical. Skip remedial explanation unless it changes the decision,
and say plainly when the user's claim is wrong. Core [evidence](core-rules/core.md#evidence) owns factual verification
and correction; this section owns only the reader relationship and communication register.

### Link format

Write every link outside code as a hyperlink, never a raw URL. Use `url-shortener` for long public references; keep
artifact URLs direct.

### Artifact links

Link the full direct URL for every merge request, pull request, CI run, report, or artifact the user must inspect.
Publish local artifacts to an authorized remote before returning. Put each link on the Done line, and never substitute a
local path, commit SHA, issue or ticket key, change description, or another shorthand reference.

### Supervised session

When the user asks for a supervised session, or a session card appears, load the `supervised-session` skill
first.

### Decision requests

When asking the user to approve a design or choice in a live reply, shape it as: 1) one lead line saying what is
proposed and that nothing is built yet; 2) when the decision has structure, a fenced `text` diagram of the components
and data flow, placed first; 3) a `# | Decision | Why` table with one row per decision being approved, at most five,
where Why states the consequence or constraint rather than internal rationale; 4) one `Not included:` line naming
explicit scope exclusions; 5) the standard closing labels, with Next naming the approval asked for and what follows it.

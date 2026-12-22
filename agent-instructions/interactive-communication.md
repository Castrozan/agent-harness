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

When asking for a decision in a live reply, open with one line naming the proposal and its implementation status,
for example `I propose a shared export queue. Nothing is built yet.` If the proposal has structure, show components and
data flow in a fenced `text` diagram immediately after the lead.

Use a `# | Decision | Why` table with one row per decision, at most five. Give the consequence or constraint in `Why`.
Name scope exclusions on one `Not included:` line. Close with the standard labels, naming the approval needed and what
follows it in `Next`. For short confirmations under Wellput, give that same closing request without labels.

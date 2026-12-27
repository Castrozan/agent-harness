### Pull or merge request description

The reader is the reviewer today and whoever finds this change in history next year. Fold logs and long evidence into
`<details>`. Past 1,000 changed lines the change is too large to review well.

Shape, in order: a standalone imperative title ("Expire sessions on password change", not "Fix bug"); what changed and
why, including the approach you rejected and the cost of the one you chose; the linked issue with enough context inline
that the link is optional; before and after evidence for anything visible; numbered verification steps; the feedback you
want; a user-facing change or release note, or "none".

Evidence that earns its place: a before and after table or screenshot pair, a GIF for an interaction, a diff for a
contract or config change, a benchmark table, a Mermaid sequence only when a cross-component flow changes. Avoid an
unfilled template, "see ticket", file-by-file narration of the diff, a terminal screenshot, and unmeasured claims like
"faster".

Bad body: "Fixed the issue with the cache."

Good body: "Users stayed logged in on other devices for up to 24 h after a password change, because session entries only
expired by TTL. This change deletes all of a user's session entries on password change. I chose delete-on-change over a
shorter TTL, which would log everyone out more often. Cost: one extra Redis SCAN per password change (p99 +4 ms in
staging). Closes #812." Then the verification steps, a reviewer question ("Is a SCAN batch size of 500 sane for accounts
with many sessions?"), and the latency table inside `<details>`.

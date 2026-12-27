# Notification delivery and uncertain outcomes

`a2a notify` posts a distinct notification ID to a pane's process-local mailbox. The observation loop delivers pending
messages only after the busy, blocked and composer checks allow input, in batches of 32 KiB, with at most 64 unread
messages including quarantined ones. Identical text is never deduplicated.

Before an input attempt the mailbox atomically claims the exact IDs and marks them `uncertain`. Only a definite refusal
before any input-producing command restores `pending`; success removes the IDs. A timeout, lost acknowledgment,
exception or interrupted worker leaves them quarantined and visible through `a2a inbox`, and no later pass submits them
again. `HerdrPromptAdapter` separates its read-only preflight refusal (`PromptNotSubmitted`) from an error after invoking
`herdr agent prompt`: Herdr can accept input before its wait reports timeout or `agent_prompt_stalled`, so a nonzero
result does not establish non-submission.

## Work delivered to a busy target

`a2a send` and `a2a ask` submit into a target that is mid-turn, and no task holds the target against the next one. Each
dispatch is its own task, deliveries to one target are serialized, and a delivered task completes when a turn observed
after its delivery ends. Cancelling any of them interrupts the turn once and cancels all of them. A composer holding
unsent text and a blocked target still refuse with 502 before any input. Notifications wait for an idle target with no
unfinished task. In Rex a Claude Code prompt is submitted with Ctrl+Enter, so a busy session reads it during the current
turn; Codex and OpenCode receive Enter.

## Explicit recovery

Read `a2a inbox PANE_ID` and correlate the exact ID with independently checked recipient evidence. An uncertain message
may have been delivered, may sit in the composer, or may not have arrived, so never infer the outcome from an idle pane,
a timeout, an empty history or a missing task record. Do not clear a draft, add Enter, or switch transports. After
confirming delivery, `a2a ack PANE_ID MESSAGE_ID` removes only that message, idempotently and without input. If evidence
proves non-submission, acknowledge the old ID and send a new notification only when that send is authorized. No automatic
retry or reset exists.

Mailboxes are process-local: a daemon restart loses pending and uncertain entries without replaying them. Missing entries
after a restart are not evidence of non-delivery and must never cause reposting. Preserve receipts before an approved
restart, and never restart the daemon to clear uncertainty.

## Remote webhook peers

Cloud agents without a herdr pane, such as the Grok bot, join as A2A peers declared in `clawde.a2a.remotePeers.<Name>`
with `servant`, `harness`, `description`, `replyTimeoutSeconds` and `delivery` (`urlFile`, `secretFile`, `secretHeader`,
`secretPrefix`). Home-manager renders `~/.config/clawde/a2a-remote-peers.json`; the daemon reads the path from
`CLAWDE_A2A_REMOTE_PEERS_FILE`, which every machine sets. Entries name files, never values. The agenix files
`~/.secrets/<peer>-a2a-webhook-url` and `-secret` are listed in
`machine-configuration/security/secrets/public-secret-sources.nix`; both paths must be absolute and outside the Nix store,
and `secretFile = null` sends no secret header.

The daemon POSTs `application/json` to the URL, with `<secretPrefix><secret>` in `secretHeader` (default
`X-A2A-Webhook-Secret`; a Bearer webhook sets `Authorization` and `"Bearer "`). Neither the secret nor the URL appears in
errors, reports or task records. `replyTimeoutSeconds` is above 0 and at most 2592000. Files are read at every delivery
and the configuration is rechecked on every observation pass: added, edited or removed entries apply without a restart,
and an invalid file keeps the previous peers. A remote peer shadows a herdr peer with the same name.

Remote peers appear in `GET /agents` with `"transport": "webhook"`, so `a2a list`, `ask`, `send` and `notify` work
unchanged. The payload carries `kind` (`task` or `notification`), `taskId`, `notificationId`, `sender`, `message`,
`expiresAt`, `replyExpected` and, for tasks, a `reply` block with a ready `curl` command to run on the daemon's host. The
first reply finishes the task (`state` `completed` by default, or `failed`); later replies get 409
`task_already_finished`, an unknown task 404, a missing `output` or other state 400, and a request over 1 MiB 413. Herdr
peers refuse the endpoint with 409. A 2xx answer is acceptance only.

A Grok bot receives the webhook through a routine; only the Grok Bot desktop app mints its key, through
`DashboardService/CreateAutomationWebhookApiKey`, and the routine's automation ID is the last segment of the webhook URL.
The bot runs in a cloud box and cannot reach the daemon's loopback, so it replies through its local command tool on the
desktop machine whose label equals `machine.hostname`, which must be connected with local tools allowed. A routine that
only wakes the chat leaves every task to time out.

| Condition | Task outcome |
| --- | --- |
| `urlFile` missing, empty or unreadable | 502, `webhook not configured` |
| `secretFile` declared but unreadable | 502, nothing sent |
| non-2xx answer, redirects included | 502, `webhook answered HTTP <code>` |
| connection error or 5 s timeout | 502, `webhook unreachable` |
| no reply within `replyTimeoutSeconds` | failed |

Only https URLs are accepted, plus plain http to loopback; redirects are never followed and proxies never used. Any
change to the transport source or the clawde-a2a service environment makes home-manager restart the daemon, which loses
the mailboxes above; changing remote peers needs no restart.

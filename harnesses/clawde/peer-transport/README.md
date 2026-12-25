# Notification delivery and uncertain outcomes

`a2a notify` posts a distinct notification ID to a pane's process-local mailbox. The observation loop delivers pending
messages only after the existing busy/blocked/composer checks allow input. Messages are batched to 32 KiB and the mailbox
holds at most 64 unread messages, including quarantined ones. No content-based deduplication suppresses legitimate new
messages with the same text.

Before an input attempt, the mailbox atomically claims the exact IDs and marks their `deliveryState` as `uncertain`.
Only a definite refusal before any input-producing command restores `pending`. A successful delivery removes those IDs.
A timeout, lost acknowledgment, unexpected exception or interrupted worker leaves the IDs quarantined and visible through
`a2a inbox`; subsequent observation passes cannot automatically submit them again. Concurrent workers cannot claim the
same batch, and session/delivery-object reconstruction during fleet reconciliation preserves the shared mailbox state.

`HerdrPromptAdapter` distinguishes its read-only preflight refusal (`PromptNotSubmitted`) from an error returned after
invoking `herdr agent prompt`. Herdr can accept input before its wait reports timeout or `agent_prompt_stalled`, so a
nonzero result from that command does not establish non-submission.

## Work delivered to a busy target

`a2a send` and `a2a ask` submit into a target that is mid-turn; no task holds the target against the next one. Each
dispatch is its own task, deliveries to one target are serialized, and every delivered task completes when a turn
observed after its delivery ends. Cancelling any of them interrupts the turn once and cancels all of them. A composer
holding unsent text and a blocked target still refuse with 502 before any input. Notifications keep waiting for an idle
target with no unfinished task.

In Rex, a prompt for Claude Code is submitted with Ctrl+Enter, so a busy session reads it during the current turn
instead of queueing it. Codex and OpenCode receive Enter.

## Explicit recovery

Read `a2a inbox PANE_ID` and correlate the exact ID with independently checked recipient evidence. An uncertain message
may have been delivered, may still be in the composer, or may not have reached it. Do not infer the outcome from an idle
pane, a timeout, an empty history or a missing task record. Do not clear a draft, add Enter, or switch transports.

After independently confirming delivery, use `a2a ack PANE_ID MESSAGE_ID` to remove only that message from the mailbox.
Acknowledgment is idempotent and sends no input. If independent evidence proves non-submission, acknowledge the old ID
and issue a new notification only when that new send is authorized. There is no automatic retry/reset endpoint for an
uncertain message. Distinct pending messages remain eligible for ordinary readiness checks.

Mailboxes remain process-local, as before this fix. A whole daemon restart loses both pending and uncertain entries;
it does not recover or replay them. Missing entries after restart are not evidence of non-delivery and must never cause
automatic reposting. Preserve operator-relevant receipts before an approved deployment restart. Do not restart the daemon
to clear uncertainty. This hotfix adds no durable message-body store or new credential/session access.

## Verification and deployment boundary

The packaged transport check includes causal accepted-then-ACK-error tests for Codex, Claude and OpenCode, native-prompt
timeout, worker interruption/restart, rename/reconciliation, exact-ID acknowledgment, distinct messages and atomic claims.
These use fake peers and temporary test HTTP servers; they do not contact production sessions. The original behavior
replayed one notification three times in three passes; the fixed behavior submits it once and exposes uncertainty.

The fleet/deployment owner integrates the tested commit and verifies the configured/running A2A source path through its
normal deployment workflow. No Herdr restart, pane/tab mutation, harness interruption or test prompt is needed for this
code change. Keep deployment separate from live incident attribution: the defect is reproduced, while B11/Orion message
and sender attribution remain unverified. Preserve the user's resumed B11 and edited history.

## Remote webhook peers

Cloud agents without a herdr pane, such as a Grok bot, join the fleet as A2A peers. Declare one per entry:

```nix
clawde.a2a.remotePeers.Gardas = {
  servant = "Gardas";
  harness = "grok";
  description = "Grok bot";
  replyTimeoutSeconds = 900;
  delivery = {
    secretHeader = "Authorization";
    secretPrefix = "Bearer ";
  };
};
```

Home-manager renders `~/.config/clawde/a2a-remote-peers.json`; the daemon reads the path from
`CLAWDE_A2A_REMOTE_PEERS_FILE`, which every machine sets even without remote peers. Each entry names files, never values:

```json
{"remotePeers": [{"name": "Gardas", "servant": "Gardas", "harness": "grok", "description": "Grok bot",
  "replyTimeoutSeconds": 900, "delivery": {"type": "webhook",
  "urlFile": "~/.secrets/gardas-a2a-webhook-url",
  "secretFile": "~/.secrets/gardas-a2a-webhook-secret", "secretHeader": "Authorization",
  "secretPrefix": "Bearer "}}]}
```

`urlFile` and `secretFile` default to those paths, where agenix decrypts
`secrets/credentials/<peer>/<peer>-a2a-webhook-url.age` and `-secret.age` once
`machine-configuration/security/secrets/public-secret-sources.nix` lists them. Both must be absolute and outside the Nix
store; `secretFile = null` sends no secret header. The secret file holds only the raw secret; the daemon sends
`<secretHeader>: <secretPrefix><secret>`, so a Bearer-token webhook sets `secretHeader = "Authorization"` and
`secretPrefix = "Bearer "`. `secretHeader` defaults to `X-A2A-Webhook-Secret` and `secretPrefix` to empty; a prefix must
be printable ASCII without line breaks and needs a `secretFile`. Neither the prefix nor the secret appears in errors,
reports or task records. `replyTimeoutSeconds` is a finite number above 0 and at most 2592000 (30 days). The daemon
reads both files at every delivery, so placing or rotating them needs no restart. Every observation pass rechecks the
configuration file and applies added, edited or removed entries in place. An unreadable or invalid file keeps the
previous remote peers and an invalid entry is skipped; both are reported on the daemon's standard error, and herdr peers
are never affected. A herdr peer with the same name shadows a remote one.

Remote peers appear in `GET /agents` with `"transport": "webhook"` and no `paneId`, and serve the agent card,
`tasks/send`, `tasks/<id>`, `tasks/<id>/cancel` and `messages`. So `a2a list`, `a2a ask Gardas`, `a2a send Gardas`
and `a2a notify Gardas` work unchanged. A remote peer holds any number of concurrent tasks.

### Webhook payload

The daemon POSTs `application/json` to the URL in `urlFile`, with `secretPrefix` and the secret in `secretHeader`:

```json
{
  "protocol": "clawde-a2a-webhook",
  "version": 1,
  "kind": "task",
  "peer": "Gardas",
  "taskId": "<uuid>",
  "notificationId": null,
  "sender": "Gawain",
  "message": "status of AP-1? — Gawain",
  "machine": {"hostname": "kira"},
  "daemon": {"baseUrl": "http://127.0.0.1:7000"},
  "createdAt": "2026-12-02T18:00:00Z",
  "expiresAt": "2026-12-02T18:15:00Z",
  "replyExpected": true,
  "reply": {
    "host": "kira",
    "method": "POST",
    "url": "http://127.0.0.1:7000/agents/Gardas/tasks/<uuid>/reply",
    "contentType": "application/json",
    "body": {"output": "<your answer>", "state": "completed"},
    "allowedStates": ["completed", "failed"],
    "command": "curl -fsS -X POST -H 'Content-Type: application/json' --data-binary @- http://127.0.0.1:7000/agents/Gardas/tasks/<uuid>/reply",
    "commandInput": "the JSON body on standard input",
    "instructions": "Run the command on host kira; the daemon listens on loopback only. Reply once: the first reply finishes the task, later replies get 409. Use state failed to report that you cannot answer."
  }
}
```

A notification has `"kind": "notification"`, a `notificationId`, a null `taskId`, `expiresAt` and `reply`, and
`"replyExpected": false`. `sender` is the signature after the last ` — ` of a task message, or the claimed sender of a
notification, and null when absent. A 2xx status is acceptance; the daemon closes the connection without reading the
body.

### Replies

The a2a client lives in its own flake input, so the reply has no `a2a` subcommand. Run on the daemon's host:

```sh
printf '%s' '{"output":"AP-1 shipped","state":"completed"}' | curl -fsS -X POST \
  -H 'Content-Type: application/json' --data-binary @- \
  http://127.0.0.1:7000/agents/Gardas/tasks/<task-id>/reply
```

`state` defaults to `completed`; `failed` fails the task with the output kept and error `Gardas reported failure`. The
first reply answers 200 with the task; later replies answer 409 `task_already_finished`; an unknown task answers 404;
a missing `output` or other state answers 400. A request announcing more than 1 MiB plus 64 KiB answers 413
`reply_request_too_large` before its body is read, and output over 1 MiB answers 413. Herdr peers refuse the endpoint
with 409.

### Grok bot routines

A Grok bot receives the webhook through a routine with a webhook trigger. The web dashboard never shows the routine's
key; only the Grok Bot desktop app mints it, through `DashboardService/CreateAutomationWebhookApiKey` on the routine's
automation ID, which is the last segment of the webhook URL.

The bot runs in a cloud box and cannot reach the daemon's loopback directly. It replies through its local command tool
on the Grok Bot desktop app machine whose label equals `machine.hostname`, so that machine must be connected with local
tools allowed. The routine prompt must answer task messages itself and run `reply.command` there with the JSON body on
standard input. A routine that only wakes the bot's chat leaves every task to time out.

### Failures

| #   | Condition                              | Task outcome                                                                                            |
| --- | -------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| 1   | `urlFile` missing, empty or unreadable | 502, failed: `delivery to Gardas failed: webhook not configured: <path> does not exist` (or `is empty`) |
| 2   | `secretFile` declared but missing      | 502, failed: `webhook secret not configured`; nothing is sent                                           |
| 3   | Non-2xx answer, redirects included     | 502, failed: `webhook answered HTTP <code>`                                                             |
| 4   | Connection error or 5 s timeout        | 502, failed: `webhook unreachable: <error type>`                                                        |
| 5   | No reply within `replyTimeoutSeconds`  | failed: `Gardas did not reply within 900s`                                                              |

A refused notification answers 502 `webhook_delivery_failed`. Only https URLs are accepted, plus plain http to
loopback. Redirects are never followed and proxies are never used, so the secret reaches only the configured URL.
Errors and task records never contain the URL or the secret. Removing an entry fails its open tasks.

### Deployment

Any change to the transport source or to the clawde-a2a service environment makes home-manager restart the daemon,
which loses its process-local notification mailboxes as described above. Adding, editing or removing remote peers
changes only the JSON file and takes effect on the next observation pass without a restart. The tests use fake local webhook servers and never call a real webhook.

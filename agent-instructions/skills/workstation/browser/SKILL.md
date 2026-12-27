---
name: browser
description: Read sites, search social media, drive Chrome.
---

### Choosing a tool

Read sites and search social platforms with [OpenCLI](references/opencli.md); use Chrome DevTools for interaction, the
user's login, or a page OpenCLI cannot read. Keep the tool the user asked for, through recovery too. Reuse this task's
own page: never open a visible window, replace a user's tab or borrow another worker.

### Chrome

For public pages `browser-task --headless URL` returns a page ID and snapshot, with separate logins. For the user's
session, or sites that detect bots, use Chrome Global, the user's real browser. On macOS run `chrome-profile` first and
stop if the profile's window is missing. Then run `chrome-devtools connect --prepare`,
`chrome-devtools connect --approve-once TOKEN`, which clicks Chrome's Allow prompt, and
`browser-task --profile NAME URL`. Check the signed-in account before editing anything.

Each new worker asks for consent again, so keep one for the task and never add a debugging port. When connecting fails,
read the reported cause and reconnect once; never loop, click coordinates or fall back to OpenCLI.

Run `chrome-devtools` commands one at a time and read the output even on exit zero. Long threads keep only visible nodes
in the page, with no sign that anything is missing: scroll in steps, collect unique nodes and check the count.

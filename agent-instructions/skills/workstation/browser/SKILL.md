---
name: browser
description: Read or fill in websites, YouTube, Reddit; drive Chrome. Tweets go to all-skills.
---

### Choosing a tool

Read sites and search social platforms with [OpenCLI](references/opencli.md); use Chrome DevTools for interaction, the
user's login, or a page OpenCLI cannot read. Keep the tool the user asked for, through recovery. Reuse this task's own
page: never open a visible window, replace a user's tab or borrow another worker's.

Show the user a page or file with `browser-task --show`, which reaches their real Chrome while hidden browsers run;
AppleScript picks a Chrome by name and can pick a hidden one. Run your own hidden browser as `chromium`, never from the
installed Chrome, whose identity it would share.

### Chrome

Open public pages headless through `browser-task`, with separate logins. For the user's session, or sites that detect
bots, use Chrome Global, their real browser, and stop if the profile's window is missing. Check the signed-in account
before editing.

Connecting presses Chrome's Allow prompt and closes its automation bar by itself: never ask the user to. Each new worker
prompts again, so keep one per task and never add a debugging port. When connecting fails, reconnect once. Read
`chrome-devtools` output even on exit zero. Long threads keep only visible nodes in the page, so collect them while
scrolling.

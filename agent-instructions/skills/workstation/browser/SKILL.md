---
name: browser
description: Open a page or file for the user; read or fill in websites, YouTube, Reddit; drive Chrome. Tweets go to all-skills.
---

### Choosing a tool

Read sites and search social platforms with [OpenCLI](references/opencli.md); use Chrome DevTools for interaction, the
user's login, or a page OpenCLI cannot read. Keep the tool the user asked for, through recovery. Reuse this task's own
page: never open a visible window, replace a user's tab or borrow another worker's.

When the user asks to open or see a page or file, run `browser-task --show`: Chrome DevTools selects it in their own
Chrome. Never use the hidden browser, `open` or AppleScript for that.

All agents share one hidden browser, which quits once unused: never launch another. A script joins it by connecting over
CDP to the address `hidden-browser lease PID` prints, and it stays open while PID lives. Only a renderer that needs its
own graphics flags starts `chromium`, never the installed Chrome, whose identity it would share.

### Chrome

Open public pages with `browser-task --headless`, in your own tabs of the shared browser, with separate logins. For the
user's session, or sites that detect bots, use Chrome Global, their real browser, and stop if the profile's window is
missing. Check the signed-in account before editing.

Connecting presses Chrome's Allow prompt and closes its automation bar by itself: never ask the user to. Each new worker
prompts again, so keep one per task and never add a debugging port. When connecting fails, reconnect once. Read
`chrome-devtools` output even on exit zero. Long threads keep only visible nodes in the page, so collect them while
scrolling.

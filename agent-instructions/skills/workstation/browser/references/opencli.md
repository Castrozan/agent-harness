### Scope

Use OpenCLI for site commands under the [browser strategy](../SKILL.md#strategy). Its isolated profiles carry their
own logins, separate from Chrome Global accounts.

### Reading a site

List a site's commands with `opencli SITE --help`. Read a page whose site has no adapter with `opencli web read`.

Get YouTube transcripts from `yt-dlp` subtitles: `opencli youtube transcript` returns empty captions. One OpenCLI job
runs at a time per machine, and a Shorts production run holds that slot throughout. While it is held, search YouTube
with `yt-dlp --flat-playlist -J "ytsearchN:QUERY"` and read a video's details with `yt-dlp -J URL`.

### Blocked sites

An authentication error means the profile lacks that login. Read X through the `twitter` skill instead. LinkedIn and
Instagram stay unreadable until Lucas chooses to sign in: report the limit without asking him to.

Reddit, Google search and Medium refuse the headless browser, and their adapters report it as a generic request
failure. Report the block; never disguise the browser or retry in a loop.

### Workflow ownership

Use `opencli` for site adapters and capability discovery. Public adapters run without a browser; browser-backed adapters
automatically acquire a complete job. Put all commands of a multi-step browser workflow inside one `opencli-run`
invocation, otherwise each invocation starts a new browser and loses its live page state. Read both commands' `--help`
for syntax. The runner owns startup, exclusive access, bounded execution and cleanup after success or failure.

Run browser-backed jobs headless. Choose a named profile with an existing login when the task needs authentication.
If initial sign-in requires a headed job, report the missing login. Concurrent jobs queue for the current owner and fail
once their wait expires; never kill another job or substitute the user's shared browser.

### Reusable site work

Inspect `opencli list` before reimplementing a supported site's extraction. Use the site's read commands when their
output matches the task, and validate completeness against the requested scope. A successful exit does not establish
that a virtualized thread or paginated collection was read completely.

When repeated work needs a new command, use `opencli adapter init`, `adapter check` and `adapter test`. Keep durable
adapters in the repository that owns their workflow. Network capture and static endpoint discovery provide evidence
for building adapters; an endpoint found in a script is a candidate until an actual request verifies its behavior.

### Reading sites

Use OpenCLI for site commands under the [browser strategy](../SKILL.md#strategy); its isolated profiles carry their own
logins, separate from Chrome Global. List commands with `opencli SITE --help` (`-f json` for structured) and read a page
without an adapter with `opencli web read`. Get YouTube transcripts from `yt-dlp` subtitles: `opencli youtube transcript`
returns empty captions. One OpenCLI job runs at a time per machine and a Shorts production run holds that slot; while it
is held, search with `yt-dlp --flat-playlist -J "ytsearchN:QUERY"` and read a video with `yt-dlp -J URL`.

An authentication error means the profile lacks that login; read X through the `twitter` skill. LinkedIn and Instagram
stay unreadable until Lucas chooses to sign in: report the limit without asking him to. Reddit, Google search and Medium
refuse the headless browser and their adapters report a generic request failure. Report the block; never disguise the
browser or retry in a loop.

### Workflows

Public adapters run without a browser; browser-backed ones acquire a job automatically. Put all commands of a multi-step
browser workflow inside one `opencli-run` invocation (`--profile`, `--headed`, `--timeout`), otherwise each invocation
starts a new browser and loses page state. Run browser-backed jobs headless, with a named profile when the task needs
authentication; if sign-in needs a headed job, report the missing login. Concurrent jobs queue and fail once their wait
expires; never kill another job or substitute the user's shared browser.

Inspect `opencli list` before reimplementing a supported site's extraction, and validate completeness against the
requested scope, since a successful exit does not prove a virtualized or paginated collection was fully read. For repeated
work needing a new command, use `opencli adapter init|check|test` and keep durable adapters in the repository that owns
the workflow. An endpoint found in a script is a candidate until a real request verifies it.

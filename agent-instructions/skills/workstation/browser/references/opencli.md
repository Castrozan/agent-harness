### Scope

Use OpenCLI for site commands under the [browser strategy](../SKILL.md#strategy); its isolated profiles carry their own
logins, separate from Chrome Global accounts. List a site's commands with `opencli SITE --help` (`-f json` for
structured). Read a page whose site has no adapter with `opencli web read`. YouTube transcripts: `opencli youtube
transcript` returns empty captions sometimes; get them from `yt-dlp` subtitles. One OpenCLI job runs at a time per
machine, and a Shorts production run holds that slot throughout; while held, search YouTube with
`yt-dlp --flat-playlist -J "ytsearchN:QUERY"` and read a video's details with `yt-dlp -J URL`.

### Blocked sites

An authentication error means the profile lacks that login; read X through the `twitter` skill. LinkedIn and Instagram
stay unreadable until Lucas chooses to sign in: report the limit without asking him to. Reddit, Google search and Medium
refuse the headless browser and their adapters report a generic request failure. Report the block; never disguise the
browser or retry in a loop.

### Workflows

Public adapters run without a browser; browser-backed adapters acquire a job automatically. Put all commands of a
multi-step browser workflow inside one `opencli-run` invocation (see its `--help`; `--profile`, `--headed`,
`--timeout`), otherwise each invocation starts a new browser and loses live page state. Run browser-backed jobs
headless. Choose a named profile with an existing login when the task needs authentication; if sign-in needs a headed
job, report the missing login. Concurrent jobs queue for the current owner and fail once their wait expires; never kill
another job or substitute the user's shared browser.

Inspect `opencli list` before reimplementing a supported site's extraction. Validate completeness against the requested
scope: a successful exit does not establish that a virtualized thread or paginated collection was read completely. For
repeated work needing a new command, use `opencli adapter init`, `adapter check` and `adapter test`, and keep durable
adapters in the repository that owns the workflow. An endpoint found in a script is a candidate until a real request
verifies it.

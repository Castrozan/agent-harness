# Denied command shapes

- `sleep-paced-loop`, `fixed-delay`: wait on the event the denial names, or on `wait-for-event file <path> --match
  <regex>` or `wait-for-event process <pid>`. A cap on the loop, `bash -c`, `read -t` or `watch` changes nothing. A tool's
  own retry flag is allowed.
- `foreground-event-wait`: run it in the background, or with a timeout of ten seconds or less.
- `foreground-wait-on-ci`: push and finish. When a verdict was asked for, read `gh run list --commit <sha>` once.
- `peer-event-stream-outside-monitor`: run `orchestrator watch` under Monitor.
- `lingering-daemon-or-service`: start it in the foreground, because in the background its children keep the task open. To
  detach, use `launch-command-detached-into-new-session <log> <command>`.
- `jq-select-filter-with-hardcoded-literal-in-flow-control`: pass the value with `--arg`; a mistyped literal matches
  nothing, silently.
- `count-piped-into-test-against-zero`: capture the output and test its shape before trusting a zero.
- `interactive-editor-or-full-screen-tui`, `git-subcommand-that-opens-an-editor`, `command-that-opens-an-editor`: use the
  batch form, such as `top -l 1`, `git commit -m` or `GIT_EDITOR=true`.
- `hammerspoon-ipc-blocks-without-timeout`: `timeout 10 hs -c '...'`.

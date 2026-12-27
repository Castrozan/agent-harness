# Denied command shapes

The denial names the rule. A wait blocks on an event, in the background or under Monitor, while you keep working.

- `sleep-paced-loop`, `fixed-delay`: wait on the event the denial names, or on `wait-for-event file <path> --match
  <regex>` or `wait-for-event process <pid>`. Capping a loop or hiding the delay in `bash -c`, `read -t` or `watch` changes
  nothing. Allowed: under one second outside a polling loop, `timeout N <cmd>`, and a tool's own interval or retry flag,
  such as `curl --retry N --retry-all-errors`.
- `foreground-event-wait`: run the same command in the background, or with a timeout of ten seconds or less.
- `foreground-wait-on-ci`: push and finish. When a verdict was asked for, read
  `gh run list --commit <sha> --json name,conclusion` once.
- `peer-event-stream-outside-monitor`: run `orchestrator watch` under Monitor, because background Bash reports only at
  exit.
- `lingering-daemon-or-service`: start it in the foreground. In the background its children keep the task open forever. To
  detach, use `launch-command-detached-into-new-session <log> <command>` and wait on the pid it prints.
- `jq-select-filter-with-hardcoded-literal-in-flow-control`: pass the value with
  `jq --arg sha "$(git rev-parse HEAD)" 'select(.headSha == $sha)'`. A mistyped literal matches nothing, silently.
- `count-piped-into-test-against-zero`: capture the output and test its shape (`= "[]"`) before trusting a zero.
- `interactive-editor-or-full-screen-tui`: use the batch form, such as `top -l 1`, `nvim --headless` or `sed -i`.
- `git-subcommand-that-opens-an-editor`, `command-that-opens-an-editor`: pass `-m`, `-F` or `--no-edit`, or set
  `GIT_EDITOR=true` and `GIT_SEQUENCE_EDITOR=true`.
- `hammerspoon-ipc-blocks-without-timeout`: `timeout 10 hs -c '...'`.

Servers, `tail -f` and `journalctl -f` are fine in the background or under Monitor.

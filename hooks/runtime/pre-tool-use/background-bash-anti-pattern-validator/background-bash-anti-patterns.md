# Denied command shapes

- `sleep-paced-loop`, `fixed-delay`: wait on the event the denial names, or on `wait-for-event file <path> --match <regex>` or
  `wait-for-event process <pid>`. A cap, `bash -c`, `read -t` or `watch` changes nothing.
- `foreground-event-wait`: run it in the background, or with a timeout of ten seconds or less. Only a subagent and
  harnesses other than Claude Code are refused: a main Claude session moves it to the background by itself.
- `foreground-wait-on-ci`: push and finish; if a verdict was asked for, read `gh run list --commit <sha>` once.
- `peer-event-stream-outside-monitor`: run `orchestrator watch` under Monitor.
- `lingering-daemon-or-service`: start it in the foreground, because in the background its children keep the task open. To
  detach, use `launch-command-detached-into-new-session <log> <command>`.
- `jq-select-filter-with-hardcoded-literal-in-flow-control`: pass the value with `--arg`.
- `count-piped-into-test-against-zero`: capture the output and test its shape first.
- An interactive editor or full-screen program: use its batch form.
- `hammerspoon-ipc-blocks-without-timeout`: `timeout 10 hs -c '...'`.

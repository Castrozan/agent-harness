# Background Bash — denied shapes

Every rule here is a hard deny. The denial names the rule; find it below, take
the right-hand shape, retry. No wait is polled: every wait blocks on an event,
runs backgrounded or under Monitor, and the agent keeps working until notified.

## jq-select-filter-with-hardcoded-literal-in-flow-control

- Wrong: `jq 'select(.headSha == "1e42771447c...")'`
- Right: `jq --arg sha "$(git rev-parse HEAD)" 'select(.headSha == $sha)'`

A typo'd literal filters to nothing silently; a derived one fails loudly.

## count-piped-into-test-against-zero

- Wrong: `[ "$(... | length)" = "0" ]`
- Right: capture the payload first and test its shape (`= "[]"`, or
  `jq -e 'type == "array"'`) before trusting a zero.

## interactive-editor-or-full-screen-tui

- Wrong: `vim file`, `top`
- Right: the program's non-interactive flag (`top -l 1`, `nvim --headless`,
  `emacs --batch`), or a non-interactive tool (`sed -i`).

## git-subcommand-that-opens-an-editor

- Wrong: `git commit`, `git commit --amend`, `git rebase -i`, `git tag -a v1`
- Right: supply the message inline (`-m`, `-F`, `--no-edit`), or set
  `GIT_EDITOR=true` / `GIT_SEQUENCE_EDITOR=true`.

## lingering-daemon-or-service

- Wrong: `rebuild --foreground`, `systemctl start foo`, `launchctl bootstrap ...`,
  `home-manager switch`, `brew services start foo`
- Right: run it in the foreground, where the harness waits on the command and
  not on a group its children hold open. If it must be detached, use
  `launch-command-detached-into-new-session <log> <command>` and block
  on `wait-for-event process <printed pid>`, then read the log.

Starting the service is fine. Asking a background task to wait on one is not:
the restarted daemon keeps the group alive past the command's own success.

Plain `rebuild` already detaches its job into a new session and returns at
once; run it, then background `rebuild wait`. Never wait on it in the
foreground.

## sleep-paced-loop and fixed-delay

Applies to foreground Bash, backgrounded Bash and Monitor on every harness. A
delay is an executed `sleep N` or `gsleep N`, a `python -c` program that only
sleeps, `watch`, a `read -t N` whose input is discarded (`_` or `</dev/null`),
and `timeout N` around a command that never ends on its own (`sleep infinity`,
`tail -f /dev/null`), including inside `bash -c` and behind `timeout`, `nohup`
or `env`. A delay inside a `while`/`until` loop, a counter loop, or a loop with
`break` is `sleep-paced-loop`; any other delay of a second or more is
`fixed-delay`. Both guess when the change lands and stall past it. A cap on the
loop does not make it an event. The denial names what the command read and the
event that ends the same wait:

| Waited on | Wait on this instead |
| --- | --- |
| background task output file | the harness's completion notification |
| CI run | `ci-watcher <run-id>`, backgrounded |
| peer agent | `a2a ask`; on herdr also `herdr agent wait`, or `orchestrator watch` under Monitor; one `orchestrator status` read when due |
| pane output | Rex: `rex wait <block>` for its command's exit; herdr: `herdr pane wait-output <pane> --match <text>` |
| process exit | background the command, or `wait-for-event process <pid>` |
| service | `systemctl start` (notify units), `wait-for-event process <MainPID>`, `docker wait` |
| desktop window | `hypruse wait_for window_open --match <title>` |
| browser page | `navigate_page` already waits for load; `evaluate_script` a MutationObserver promise |
| local endpoint | `wait-for-event file <log> --match <ready line>`, or `curl --retry-connrefused` |
| file content | `wait-for-event file <path> --match <regex>` |
| file or directory change | one-shot `inotifywait -e <events> <path>` on Linux, backgrounded; never `-m` |
| merge request | backgrounded `ci-watcher <pipeline-id>`, then one read; auto-merge when waiting to merge |
| remote API | one read when due, or one backgrounded `curl --retry N --retry-all-errors` |

Named exceptions, the only delays allowed:

- `sub-second-input-pacing`: delays under one second outside any polling loop,
  such as gaps between synthetic key or pointer events.
- Not delays at all: `timeout N <cmd>`, a tool's own interval or retry flag
  (`gh run watch --interval`, `curl --retry-delay`, `nvidia-smi --loop`),
  `sleep infinity`, and sleep text the shell never runs (quoted arguments,
  heredoc bodies written to files, a program's own logic in a script file).

## peer-event-stream-outside-monitor

- Wrong: `orchestrator watch --workspace <id>` with `run_in_background: true`
- Right: the same command under the Monitor tool.

Backgrounded Bash notifies once, when the command exits, and this stream never
exits. Monitor delivers each line as an event.

## Allowed background waits

A backgrounded command that waits is allowed only in one of these shapes:

- A native blocking wait: `ci-watcher`, `wait-for-event`, `wait <pid>`, `rex
  wait <block>`, or `herdr agent wait <pane> --until done` on herdr.
- `peer-event-stream-under-monitor`: `orchestrator watch` under Monitor.

One-shot jobs that do not loop (a build, a test run, a server) are not waits
and stay allowed.

## foreground-wait-on-ci

- Wrong: `gh run watch <id>`, `gh pr checks <n> --watch`
- Right: background `ci-watcher <run-id>` and let the harness report its exit,
  or read `gh run list --commit <sha> --json name,conclusion` once when a
  verdict is actually due.

The wait is minutes long, and every progress redraw it prints lands in the
context. Backgrounded it costs nothing; in the foreground it buys dead time
with tokens. Reading about a run stays allowed: `gh run list`, `gh run view`,
`gh run watch --help`, and grepping for the string all pass.

## foreground-event-wait

Every harness. Background means `run_in_background: true` where the harness has
it, otherwise `launch-command-detached-into-new-session <log> <command>`.

- Wrong: `herdr agent wait <pane> --until done`, `herdr pane wait-output <pane>
  --match X --timeout 600000`, `wait-for-event process <pid>`, `docker wait
  <name>`, `hypruse wait_for ... --timeout 60`, `ci-watcher <run>`,
  `dotfiles-workflow-wait <run>`, or any command under a `timeout` above five
  seconds, in the foreground
- Right: the same command in the background; keep working and act on its
  completion.

A blocking wait is the right primitive and the wrong place: in the foreground
it parks the session for the whole wait. Only a wait bounded to five seconds or
less, by a `timeout` wrapper or the tool's own timeout flag, stays in the
foreground. A CI wait never qualifies.

## Still allowed

Servers, `tail -f` and `journalctl -f` are legitimate background work and the
intended input for the Monitor tool. Pagers (`less`, `more`, `man`) and
`git add -p` detect the non-TTY and exit on their own.

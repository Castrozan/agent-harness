# Monitor tool - streaming patterns

Monitor delivers each stdout line as its own `<event>` only if the line reaches its stdout pipe at once. The shapes below
make it batch everything into one end-of-stream notification. If the PreToolUse validator rejected your Monitor
command, find the named rule, rewrite the command and retry.

## python-without-u

Python block-buffers stdout when it is not a TTY.

- Wrong: `python3 worker.py`
- Right: `python3 -u worker.py`, or `PYTHONUNBUFFERED=1 python3 worker.py` (also covers nested Python and wrapped
  commands such as `make` or `pytest`)

## grep-without-line-buffered

- Wrong: `tail -f app.log | grep ERROR`
- Right: `tail -f app.log | grep --line-buffered ERROR` (`rg --line-buffered` for ripgrep)

## sed-without-u

- Wrong: `journalctl -f | sed 's/foo/bar/'`
- Right: `journalctl -f | sed -u 's/foo/bar/'` or `--unbuffered`. BSD sed on macOS uses `-l`.

## awk-needs-fflush

GNU awk has no global flag.

- Wrong: `tail -f app.log | awk '/ERROR/ {print}'`
- Right: `awk '/ERROR/ {print; fflush()}'`, or `mawk -W interactive '/ERROR/ {print}'`

## stderr-only-without-redirect

Monitor watches stdout only. Stderr bytes reach the output file but never trigger an event, and `git fetch`, `git push`,
`curl -v`, `npm install`, `cargo build` and similar tools put their progress there.

- Wrong: `git fetch --verbose origin main`
- Right: `git fetch --verbose origin main 2>&1`

## rapid-bursts

Lines within 200 ms of each other coalesce into one event by design; emit fewer, larger lines or accept the batching.

## Limits

Monitor cannot react to lines without a trailing newline, to stderr, or to binaries that buffer on `isatty()` with no
flag to stop it (some Go and Rust CLIs); try `stdbuf -oL` or accept batched output. `tail -f`, `journalctl -f`,
`python3 -u`, `grep --line-buffered`, `sed -u`, shell `echo` and `printf` with `\n`, and `cat` or `tr` in a pipe stream
per line.

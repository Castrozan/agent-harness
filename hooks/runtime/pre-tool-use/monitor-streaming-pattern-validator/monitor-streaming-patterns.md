# Monitor streaming

Monitor reports a line only once it reaches stdout. Rewrite the shape the denial names and retry.

- `python-without-u`: `python3 -u worker.py`, or `PYTHONUNBUFFERED=1` when `make` or `pytest` wraps it.
- `grep-without-line-buffered`: `grep --line-buffered`, also for `rg`.
- `sed-without-u`: `sed -u`, or `sed -l` on macOS.
- `awk-needs-fflush`: `awk '/ERROR/ {print; fflush()}'`.
- `stderr-only-without-redirect`: add `2>&1`; `git fetch`, `git push`, `curl -v`, `npm install` and `cargo build` report on
  stderr.
- `rapid-bursts`: lines within 200 ms arrive as one event, so emit fewer.

`tr`, `cut` and some Go or Rust programs buffer without a flag: try `stdbuf -oL`, or accept one final batch.

# Monitor streaming

Monitor reports a line only once it reaches stdout: `python3 -u`, `grep --line-buffered`, `sed -u` (`-l` on macOS),
`fflush()` in awk, and `2>&1` for tools that report on stderr, such as `git push`, `curl -v` or `cargo build`. Lines within
200 ms arrive as one event, so emit fewer.

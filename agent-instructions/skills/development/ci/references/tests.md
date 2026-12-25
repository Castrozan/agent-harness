### What belongs on CI

The [testing chapter](../../coding/references/testing.md) owns whether a test is worth adding. Run checks that take
seconds, such as format and line limits, in a hook before the push as well. Otherwise the shared branch turns red for
them.

### Independent of the machine

A runner has fewer cores than a workstation, another home directory, no login session and no saved credentials. Take the
clock, random seed, time zone, temporary directory and network from the test. Bind port zero and read the port back.

### Independent of each other

Run the suite in random order and print the seed, so a hidden dependency shows up and can be replayed. Give every
parallel worker its own database or directory.

### Waiting inside a test

Wait for the event with a generous limit, never for a fixed time. Do not assert elapsed time on a shared runner; count
the work done instead.

### End to end tests

Start the application once and isolate each test by its data. Sign in through the API, except in the test of signing in.
Save the trace or screenshot only when a test fails.

### Flaky tests

Replay the printed seed with the runner's core count. Look first for shared state, a fixed sleep, a real clock or a real
network call. After the fix, run the test many times to show it holds.

### Failure output

Print the failing test's name, expected and actual values in the job log, and let the remaining tests finish so one run
reports every failure.

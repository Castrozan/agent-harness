### Window and app queries lie

The window list returns one borderless layer-zero window per Space at the screen origin for nearly every regular
application: full width, exactly as tall as the menu bar, empty name. A window count therefore says "has windows" for an
app that has none; filter on that geometry. The running-applications list comes from run-loop notifications, so a daemon
that polls with a bare sleep and never spins a run loop keeps returning exited processes and misses new ones. Reading
screen size through Finder's desktop bounds needs an automation grant under launchd (it silently falls back) and hangs
forever over SSH; query the hardware profile instead.

The accessibility window filter is asynchronous and under-reports right after a config reload while it warms its cache,
and the all-windows query comes back empty during a Space transition. Logic that reads those results and then deletes or
rewrites persisted state collapses every window onto one workspace. Never delete an assignment or gate one on an
accessibility query result; make assignments write-only and let a missing window simply not be moved.

### Hammerspoon probes

Timers returned by scheduling calls are garbage collected unless retained in a global, so a probe assigned to a local
silently never fires. Finding a window by title returns no value rather than nil here, so stringifying the result
raises. Polling all windows at high frequency starves Hammerspoon itself. The default window animation duration applies
to programmatic frame changes, so parking a window far off-screen interpolates the whole distance and leaves it visible
for most of the animation; use a zero duration for parking.

### Apps that rewrite their own settings

A browser that rewrites its accelerator table at every launch restores the default binding of any command whose default
was removed and drops user additions it does not accept, so a keybinding override there silently reverts; remap at the
keystroke layer instead. Autoupdate is the same: the managed-preference policy that disables it is inert on a Mac without
device management and fails silently, so the browser updates anyway; removing the updater and blocking its install roots
is what holds. A terminal emulator resolves and pins its config path at startup: a rebuild swaps the symlink to a
brand-new store path, so config edits do not apply until it restarts.

A window title's profile separator is locale-dependent (a dash in one locale, a colon in another), so automation that
identifies a window by parsing its title breaks on a machine with a different language. Match on the profile name alone,
or query the application directly.

### Misleading symptoms

A tool's icon bouncing in the Dock is typically its bundled updater raising an update-available nag, not the tool
restarting. Check the suspected daemon's own log for actual activity before blaming it. When a package manager owns the
cask, the self-check is redundant and can be turned off at the source.

On a headless Mac driven only over SSH there is no working path to a screenshot of rendered window content: the capture
tool exits with an image-creation failure because the SSH process sits outside the GUI audit session, and running it as
the console user through launchd fails on the missing privacy grant. Verify rendered output from artifacts the renderer
already writes rather than capturing the screen.

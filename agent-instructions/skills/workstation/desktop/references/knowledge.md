### Window and app queries lie

The window list returns one borderless layer-zero window per Space at the screen origin (full width, menu-bar height,
empty name) for nearly every app, so a window count says "has windows" for an app with none: filter on that geometry. The
running-applications list comes from run-loop notifications, so a daemon polling with a bare sleep returns exited
processes. Finder's desktop bounds need an automation grant under launchd (silent fallback) and hang over SSH; query the
hardware profile for screen size.

The accessibility window filter under-reports after a config reload and comes back empty during a Space transition.
Never delete or rewrite persisted assignments based on such a result, which collapses every window onto one workspace.

### Hammerspoon

Timers from scheduling calls are garbage collected unless held in a global. Finding a window by title returns no value
rather than nil here, so stringifying it raises. High-frequency polling of all windows starves Hammerspoon. The default
window animation applies to programmatic moves, so parking a window off-screen stays visible: use a zero duration.

### Apps that rewrite their settings

A browser that rewrites its accelerator table at every launch drops user keybinding overrides, so remap at the
keystroke layer. Its managed-preference policy for disabling autoupdate is inert on a Mac without device management;
removing the updater and blocking its install roots is what holds. A terminal emulator pins its config path at startup
and a rebuild swaps the symlink to a new store path, so config edits apply only after restart. Window titles carry a
locale-dependent profile separator (dash or colon): match on the profile name alone.

A bouncing Dock icon is usually a bundled updater nag, not a restart: check the daemon's own log before blaming it. A
headless Mac driven over SSH cannot screenshot rendered windows: verify from artifacts the renderer writes.

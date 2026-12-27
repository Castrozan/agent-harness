### Window and app queries lie

The window list returns one borderless layer-zero window per Space at the screen origin (full width, menu-bar height,
empty name) for nearly every app, so a window count says "has windows" for an app with none: filter on that geometry. The
running-applications list comes from run-loop notifications, so a daemon polling with a bare sleep returns exited
processes. Finder's desktop bounds need an automation grant under launchd (silent fallback) and hang over SSH; query the
hardware profile for screen size.

The accessibility window filter under-reports after a config reload and comes back empty during a Space transition.
Never delete or rewrite persisted assignments based on such a result, which collapses every window onto one workspace.

### Hammerspoon and app settings

Hammerspoon timers are garbage collected unless held in a global, and a window-by-title lookup returns no value rather
than nil. A parked window stays visible during the default animation: use a zero duration. A browser that rewrites its
accelerator table at every launch drops keybinding overrides, so remap at the keystroke layer; its autoupdate policy is
inert on a Mac without device management, and only removing the updater and blocking its install roots holds. A
terminal emulator pins its config path at startup and a rebuild swaps the symlink to a new store path, so edits apply
only after restart. Window titles carry a locale-dependent profile separator: match on the profile name alone.

A bouncing Dock icon is usually a bundled updater nag, not a restart. A headless Mac driven over SSH cannot screenshot
rendered windows: verify from artifacts the renderer writes.

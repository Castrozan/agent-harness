### Window and app queries lie

The window list returns one borderless layer-zero window per Space at the screen origin (full width, menu-bar height,
empty name) for some apps, so a window count says "has windows" for an app with none: filter on that geometry. The
running-applications list comes from run-loop notifications, so a daemon polling with a bare sleep returns exited
processes.

After a config reload, Hammerspoon's window filter misses windows in other Spaces until each is used. Never delete or
rewrite persisted assignments because a window is absent from it.

### Hammerspoon and app settings

Hammerspoon timers are garbage collected unless held in a global. A browser that rewrites its accelerator table at every
launch drops keybinding overrides, so remap at the keystroke layer. Its autoupdate policy is inert on a Mac without
device management, and only removing the updater and blocking its install roots holds. A terminal emulator pins its
config path at startup and a rebuild swaps the symlink to a new store path, so edits apply only after restart. Window
titles carry a locale-dependent profile separator: match on the profile name alone.

A bouncing Dock icon is usually a bundled updater nag, not a restart. A headless Mac driven over SSH cannot screenshot
rendered windows: verify from artifacts the renderer writes.

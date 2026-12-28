{
  config,
  lib,
  pkgs,
  ...
}:
{
  home.file.".config/opencode/rex-session/tui.js".source = config.lib.file.mkOutOfStoreSymlink (
    pkgs.liveCheckoutPath ./scripts/rex-session.js
  );
  home.file.".config/opencode/wellkept-failure/tui.js".source = config.lib.file.mkOutOfStoreSymlink (
    pkgs.liveCheckoutPath ./scripts/wellkept-failure.js
  );
  home.file.".config/opencode/cli.json".text = builtins.toJSON {
    "$schema" = "https://opencode.ai/v2/cli.json";
    theme.name = "kanagawa";
    plugins = lib.optional pkgs.stdenv.hostPlatform.isLinux "./herdr-session" ++ [
      "./rex-session"
      "./wellkept-failure"
    ];
    mouse = true;
    diffs.view = "auto";
    session.sidebar = "hide";
    keybinds = {
      "session.undo" = "ctrl+e,<leader>u";
      "session.first" = "ctrl+g,ctrl+home,alt+home";
      "session.last" = "ctrl+alt+g,ctrl+end";
      "session.line.up" = "ctrl+alt+y,shift+pageup";
      "session.line.down" = "ctrl+alt+e,shift+pagedown";
    };
    attention = {
      notifications = true;
      sound = false;
      volume = 0.4;
    };
  };
}

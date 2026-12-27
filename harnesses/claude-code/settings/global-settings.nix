{
  pkgs,
  lib,
  config,
  hostname,
  ...
}:
let
  pluginsConfig = import ../plugins/language-server-packages.nix { inherit pkgs; };

  privateMarketplacePluginsPath =
    ../../../../private-configuration/machines + "/${hostname}/claude-plugins.nix";
  privateMarketplacePlugins =
    if builtins.pathExists privateMarketplacePluginsPath then
      import privateMarketplacePluginsPath
    else
      { };

  linuxSessionHooks = lib.optionalAttrs pkgs.stdenv.hostPlatform.isLinux {
    hooks.SessionStart = [
      {
        matcher = "*";
        hooks = [
          {
            type = "command";
            command = "bash ${lib.escapeShellArg "${config.home.homeDirectory}/.claude/hooks/herdr-agent-state.sh"} session";
            timeout = 10;
          }
        ];
      }
    ];
  };

  machineSettings = pkgs.writeText "claude-machine-settings.json" (
    builtins.toJSON (linuxSessionHooks // privateMarketplacePlugins)
  );
  claudeGlobalSettingsJson =
    pkgs.runCommandLocal "claude-settings.json"
      {
        nativeBuildInputs = [ pkgs.jq ];
      }
      ''
        jq -s '.[0] as $base | .[1] as $generated | $base * $generated |
          .hooks.SessionStart = ($generated.hooks.SessionStart + ($base.hooks.SessionStart // []))' \
          ${machineSettings} ${config.agentPlugins.bundle}/plugin/native/claude/hooks.json > "$out"
      '';

in
{
  imports = [
    ./workarounds
  ];

  home = {
    inherit (pluginsConfig) packages;

    file = {
      ".claude/.keep".text = "";
      ".claude/statusline-command.sh".source = config.lib.file.mkOutOfStoreSymlink (
        pkgs.liveCheckoutPath ./statusline/statusline-command.sh
      );
      ".claude/statusline-command-git-segment.sh".source = config.lib.file.mkOutOfStoreSymlink (
        pkgs.liveCheckoutPath ./statusline/statusline-command-git-segment.sh
      );
      ".claude/statusline-command-json-segments.sh".source = config.lib.file.mkOutOfStoreSymlink (
        pkgs.liveCheckoutPath ./statusline/statusline-command-json-segments.sh
      );
      ".claude/settings.json.nix-source".source = claudeGlobalSettingsJson;
      ".claude/keybindings.json".source = config.lib.file.mkOutOfStoreSymlink (
        pkgs.liveCheckoutPath ./keybindings.json
      );
      ".claude/CLAUDE.md".source = config.lib.file.mkOutOfStoreSymlink (
        pkgs.liveCheckoutPath ../../../agent-instructions/core-rules/core.md
      );
    };
  };
}

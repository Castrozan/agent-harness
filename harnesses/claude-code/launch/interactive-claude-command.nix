{
  config,
  lib,
  pkgs,
  ...
}:
let
  claudeMods = import ../plugins/mods { inherit pkgs; };

  interactiveInstructions = import ./interactive-session-instructions.nix {
    inherit pkgs lib;
    inherit (config.home) homeDirectory;
    crayonGuide = claudeMods.crayonGuideWithheldBySecDefault;
  };

  claudeExecutable = lib.getExe config.claude.unwrappedPackage;

  interactiveSessionSettings = {
    pluginConfigs = claudeMods.interactiveSessionPluginConfigs;
    voiceEnabled = false;
    voice.enabled = false;
  };

  interactiveSessionSettingsFile = pkgs.writeText "claude-interactive-session-settings.json" (
    builtins.toJSON interactiveSessionSettings
  );

  claudePackage = pkgs.writeShellApplication {
    name = "claude";
    bashOptions = [ ];
    runtimeEnv = {
      CLAUDE_LAUNCHER_BINARY = claudeExecutable;
      CLAUDE_LAUNCHER_SYSTEM_PROMPT_FILE = interactiveInstructions.joinedPath;
      CLAUDE_LAUNCHER_INSTRUCTIONS_REFRESH = "${interactiveInstructions.refresh}";
      CLAUDE_LAUNCHER_SETTINGS_FILE = "${interactiveSessionSettingsFile}";
      CLAUDE_LAUNCHER_PLUGIN_DIRECTORY = "${claudeMods.interactiveSessionModsDirectory}";
      CLAUDE_LAUNCHER_MANAGED_PLUGIN_DIRECTORY = "${claudeMods.managedSessionModsDirectory}";
      CLAUDE_LAUNCHER_JQ = lib.getExe pkgs.jq;
    };
    text = ''exec ${pkgs.bash}/bin/bash ${pkgs.liveCheckoutPath ../scripts/launch-interactive-claude.sh} "$@"'';
  };
in
{
  options.claude = {
    package = lib.mkOption {
      type = lib.types.package;
      default = claudePackage;
      readOnly = true;
      description = "The package exposed as the plain claude command, carrying the interactive prompt and mods.";
    };

    interactiveSessionSettings = lib.mkOption {
      type = lib.types.attrsOf lib.types.anything;
      default = interactiveSessionSettings;
      readOnly = true;
      description = "The settings the plain claude command layers onto every interactive session, including interactive mod options.";
    };

    interactiveSessionModsDirectory = lib.mkOption {
      type = lib.types.path;
      default = claudeMods.interactiveSessionModsDirectory;
      readOnly = true;
      description = "The directory of mods the plain claude command loads with --plugin-dir, for a non-interactive launcher that must give its sessions the same mods.";
    };

    interactiveSessionSystemPromptFile = lib.mkOption {
      type = lib.types.str;
      default = interactiveInstructions.joinedPath;
      readOnly = true;
      description = "The system prompt file the plain claude command appends and exports as the interactive session marker, for a non-interactive launcher whose sessions a human drives.";
    };

  };

  config.home = {
    packages = [ claudePackage ];
    activation.joinClaudeInteractiveInstructions = lib.hm.dag.entryAfter [
      "linkGeneration"
    ] "run ${interactiveInstructions.refresh}";

    activation.removeDanglingClaudeBackup = lib.hm.dag.entryAfter [ "linkGeneration" ] ''
      claudeBackup="${config.home.homeDirectory}/.local/bin/claude.bak"
      if [ -L "$claudeBackup" ] && [ ! -e "$claudeBackup" ]; then
        run ${pkgs.coreutils}/bin/rm -- "$claudeBackup"
      fi
    '';
    file.".local/bin/claude" = {
      source = "${claudePackage}/bin/claude";
      force = true;
    };
  };
}

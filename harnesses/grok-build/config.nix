{
  pkgs,
  lib,
  config,
  inputs,
  hostname ? "",
  ...
}:
let
  privateConfigRoot = ../../../private-configuration;
  homeDir = config.home.homeDirectory;
  grokConfigTomlFormat = pkgs.formats.toml { };
  grokConfigSeedPython = pkgs.python312.withPackages (pythonPackages: [ pythonPackages.tomli-w ]);

  hookScripts = import ../../hooks/flat-hook-scripts-directory.nix { inherit pkgs lib; };
  dispatchers = (import ../../hooks/runtime/event-to-dispatcher-map.nix).dispatchersByEvent;
  folderScopedToolsFile = privateConfigRoot + "/machines/${hostname}/folder-scoped-tools.json";
  machinePluginsFile = privateConfigRoot + "/machines/${hostname}/claude-plugins.nix";
  folderScopedTools = lib.optionalAttrs (builtins.pathExists folderScopedToolsFile) (
    lib.importJSON folderScopedToolsFile
  );
  machinePlugins = lib.optionals (builtins.pathExists machinePluginsFile) (
    lib.attrNames (import machinePluginsFile).enabledPlugins
  );
  pluginNameAndMarketplace = lib.splitString "@";
  folderScopedPluginNames = map (plugin: lib.head (pluginNameAndMarketplace plugin)) (
    lib.filter (
      plugin:
      lib.elem (lib.last (pluginNameAndMarketplace plugin)) (folderScopedTools.marketplaces or [ ])
    ) machinePlugins
  );
  allowlistPath = privateConfigRoot + "/machines/${hostname}/claude-prohibited-words-allowed.nix";
  allowedWords =
    if hostname != "" && builtins.pathExists allowlistPath then import allowlistPath else [ ];
  allowlistAssignment = lib.optionalString (
    allowedWords != [ ]
  ) "PROHIBITED_WORDS_ALLOWED=${lib.escapeShellArg (lib.concatStringsSep "," allowedWords)} ";
  hookCommand =
    event:
    (lib.optionalString (event == "PreToolUse") allowlistAssignment)
    + "${hookScripts}/run-hook ${dispatchers.${event}} --surface=grok";
  hookEntry =
    event: timeout: matcher:
    (lib.optionalAttrs (matcher != null) { inherit matcher; })
    // {
      hooks = [
        {
          type = "command";
          command = hookCommand event;
          inherit timeout;
        }
      ];
    };

  sharedMcpServers = lib.mapAttrs (
    _: server:
    {
      inherit (server) command;
    }
    // lib.optionalAttrs (server ? args && server.args != [ ]) {
      inherit (server) args;
    }
    // lib.optionalAttrs (server ? env && server.env != { }) {
      inherit (server) env;
    }
  ) (import ../../agent-instructions/production-plugin/mcp-servers.nix { inherit pkgs inputs; });

  configuredMcpServers = lib.mapAttrs (
    _: server:
    lib.optionalAttrs (server.command != null) {
      inherit (server) command;
    }
    // lib.optionalAttrs (server.command != null && server.args != [ ]) {
      inherit (server) args;
    }
    // lib.optionalAttrs (server.environment != { }) {
      env = server.environment;
    }
    // lib.optionalAttrs (server.url != null) {
      inherit (server) url;
    }
    // lib.optionalAttrs (server.headers != { }) {
      inherit (server) headers;
    }
    // lib.optionalAttrs (server.startupTimeoutSeconds != null) {
      startup_timeout_sec = server.startupTimeoutSeconds;
    }
  ) config.grokBuild.mcpServers;

  allMcpServers = sharedMcpServers // configuredMcpServers;

  grokMcpServerBearerTokenFiles = builtins.toJSON (
    lib.mapAttrs (_: server: server.bearerTokenFile) (
      lib.filterAttrs (_: server: server.bearerTokenFile != null) config.grokBuild.mcpServers
    )
  );

  grokConfigSource = grokConfigTomlFormat.generate "grok-config.toml" (
    {
      cli = {
        auto_update = false;
      };
      ui.status_line = {
        type = "command";
        command = "${pkgs.nodejs_22}/bin/node ${pkgs.liveCheckoutPath ../../../tools/wellkept/src/status-segment.mjs} grok";
      };
      features = {
        telemetry = false;
        feedback = false;
      };
      subagents = {
        enabled = true;
      };
      compat = {
        claude = {
          rules = false;
          hooks = false;
          agents = false;
          mcps = true;
          skills = true;
        };
      };
      plugins.disabled = folderScopedPluginNames;
      skills = {
        disabled = folderScopedTools.skills or [ ];
        paths = [
          "${homeDir}/.local/share/agent-plugins/dotfiles/plugin/skills"
        ];
      };
      hooks = {
        SessionStart = [ (hookEntry "SessionStart" 5 ".*") ];
        PostCompact = [
          {
            hooks = [
              {
                type = "command";
                command = "${pkgs.nodejs_22}/bin/node ${pkgs.liveCheckoutPath ../../../tools/wellkept/bin/wellkept.mjs} hold --harness grok --budget 4000";
                timeout = 5;
              }
            ];
          }
        ];
        UserPromptSubmit = [ (hookEntry "UserPromptSubmit" 5 null) ];
        PreToolUse = [ (hookEntry "PreToolUse" 10 ".*") ];
        PostToolUse = [
          (hookEntry "PostToolUse" 15
            "Bash|run_terminal_command|bash|Shell|Skill|Edit|Write|search_replace|write"
          )
        ];
        PostToolUseFailure = [ (hookEntry "PostToolUse" 15 "Bash|run_terminal_command|bash|Shell") ];
        Stop = [ (hookEntry "Stop" 15 null) ];
        SubagentStop = [ (hookEntry "SubagentStop" 5 null) ];
      };
    }
    // lib.optionalAttrs (allMcpServers != { }) {
      mcp_servers = allMcpServers;
    }
  );
in
{
  options.grokBuild = {
    mcpServers = lib.mkOption {
      type = lib.types.attrsOf (lib.types.submodule ./mcp-server-module.nix);
      default = { };
      description = "Private MCP servers merged into the authoritative Grok Build configuration.";
    };
  };

  config = {
    assertions =
      lib.mapAttrsToList (serverName: server: {
        assertion = (server.command != null) != (server.url != null);
        message = "grokBuild.mcpServers.${serverName} must declare exactly one of command or url";
      }) config.grokBuild.mcpServers
      ++ lib.mapAttrsToList (serverName: server: {
        assertion = server.bearerTokenFile == null || server.url != null;
        message = "grokBuild.mcpServers.${serverName}.bearerTokenFile requires an HTTP url";
      }) config.grokBuild.mcpServers;

    home = {
      file.".grok/config.toml.nix-source".source = grokConfigSource;

      activation.seedGrokConfigAsMutableFile = {
        after = [
          "writeBoundary"
          "linkGeneration"
          "agenix"
          "disableAgenixLaunchdRestartLoop"
        ];
        before = [ ];
        data = ''
          export GROK_CONFIG_FILE="$HOME/.grok/config.toml"
          export NIX_SOURCE="$HOME/.grok/config.toml.nix-source"
          export GROK_MCP_SERVER_BEARER_TOKEN_FILES=${lib.escapeShellArg grokMcpServerBearerTokenFiles}
          ${grokConfigSeedPython}/bin/python3 ${./config}/seed_grok_config_mutable.py
        '';
      };
    };
  };
}

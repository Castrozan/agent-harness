{
  pkgs,
  lib,
  config,
  latest,
  isDarwin,
  ...
}:
let
  homeDir = config.home.homeDirectory;
  codexConfigTomlFormat = pkgs.formats.toml { };
  codexConfigSeedPython = pkgs.python312.withPackages (pythonPackages: [ pythonPackages.tomli-w ]);
  mcpServerModule = {
    options = {
      command = lib.mkOption {
        type = lib.types.nullOr lib.types.str;
        default = null;
        description = "Launcher command for a private stdio MCP server.";
      };
      args = lib.mkOption {
        type = lib.types.listOf lib.types.str;
        default = [ ];
        description = "Arguments passed to the private stdio MCP server command.";
      };
      environment = lib.mkOption {
        type = lib.types.attrsOf lib.types.str;
        default = { };
        description = "Environment variables passed to the private stdio MCP server.";
      };
      url = lib.mkOption {
        type = lib.types.nullOr lib.types.str;
        default = null;
        description = "Endpoint for a private HTTP MCP server.";
      };
      startupTimeoutSeconds = lib.mkOption {
        type = lib.types.nullOr lib.types.ints.positive;
        default = null;
        description = "Startup timeout for the MCP server.";
      };
      bearerTokenFile = lib.mkOption {
        type = lib.types.nullOr lib.types.str;
        default = null;
        description = "Path to an agenix file whose value becomes the HTTP bearer token.";
      };
    };
  };
  configuredMcpServers = lib.mapAttrs (
    _: server:
    lib.optionalAttrs (server.command != null) {
      inherit (server) command args;
    }
    // lib.optionalAttrs (server.environment != { }) {
      env = server.environment;
    }
    // lib.optionalAttrs (server.url != null) {
      inherit (server) url;
    }
    // lib.optionalAttrs (server.startupTimeoutSeconds != null) {
      startup_timeout_sec = server.startupTimeoutSeconds;
    }
  ) config.codex.mcpServers;
  trustedProjectParentDirectories = [
    "${homeDir}/repo"
  ];
  codexMcpServerBearerTokenFiles = builtins.toJSON (
    lib.mapAttrs (_: server: server.bearerTokenFile) (
      lib.filterAttrs (_: server: server.bearerTokenFile != null) config.codex.mcpServers
    )
  );
  subagentRoleDirectory = "${config.agentPlugins.bundle}/.agents/plugins/dotfiles/native/codex/agents";
  canonicalSubagentNames = map (lib.removeSuffix ".md") (
    builtins.attrNames (
      lib.filterAttrs (fileName: fileType: fileType == "regular" && lib.hasSuffix ".md" fileName) (
        builtins.readDir ../../agent-instructions/rulesync/sources/subagents
      )
    )
  );
  codexConfigSeed = pkgs.writeShellScript "seed-codex-config" ''
    export CODEX_CONFIG="$HOME/.codex/config.toml"
    export NIX_SOURCE="$HOME/.codex/config.toml.nix-source"
    export CODEX_TRUSTED_PROJECT_PARENT_DIRECTORIES=${lib.escapeShellArg (lib.concatStringsSep "\n" trustedProjectParentDirectories)}
    export CODEX_MCP_SERVER_BEARER_TOKEN_FILES=${lib.escapeShellArg codexMcpServerBearerTokenFiles}
    exec ${codexConfigSeedPython}/bin/python3 ${pkgs.liveCheckoutPath ./config/seed_codex_config_mutable.py}
  '';

  codexConfigSource = codexConfigTomlFormat.generate "codex-config.toml" {
    projects = {
      "${homeDir}".trust_level = "trusted";
      "${homeDir}/.dotfiles".trust_level = "trusted";
    };
    mcp_servers = configuredMcpServers;
    agents = lib.genAttrs canonicalSubagentNames (subagentName: {
      config_file = "${subagentRoleDirectory}/${subagentName}.toml";
    });
    plugins = config.codex.pluginSettings;
  };
in
{
  options.codex = {
    configSeedExecutable = lib.mkOption {
      type = lib.types.package;
      default = codexConfigSeed;
      readOnly = true;
      description = "Merges the shared Codex settings with this machine's generated ones into the live configuration file.";
    };

    mcpServers = lib.mkOption {
      type = lib.types.attrsOf (lib.types.submodule mcpServerModule);
      default = { };
      description = "Private MCP servers merged into the authoritative Codex configuration.";
    };
    pluginSettings = lib.mkOption {
      inherit (codexConfigTomlFormat) type;
      default = { };
      description = "Private plugin settings written under plugins in the Codex configuration.";
    };
  };

  config = {
    codex.mcpServers.session-decline = {
      command = "${pkgs.nodejs_22}/bin/node";
      args = [ "${pkgs.liveCheckoutPath ../../session-decline/codex-statusline-server.mjs}" ];
    };

    assertions =
      lib.mapAttrsToList (serverName: server: {
        assertion = (server.command != null) != (server.url != null);
        message = "codex.mcpServers.${serverName} must declare exactly one of command or url";
      }) config.codex.mcpServers
      ++ lib.mapAttrsToList (serverName: server: {
        assertion = server.bearerTokenFile == null || server.url != null;
        message = "codex.mcpServers.${serverName}.bearerTokenFile requires an HTTP url";
      }) config.codex.mcpServers;

    home = {
      file = {
        ".codex/config.toml.nix-source".source = codexConfigSource;
      };

      activation = {
        removeCodexNotificationHelper = lib.mkIf isDarwin (
          lib.hm.dag.entryAfter [ "writeBoundary" ] ''
            if [ -x /opt/homebrew/bin/alerter ]; then
              HOMEBREW_NO_AUTOREMOVE=1 HOMEBREW_NO_AUTO_UPDATE=1 /opt/homebrew/bin/brew uninstall --formula alerter
            fi
          ''
        );

        seedCodexConfigAsMutableFile = {
          after = [
            "writeBoundary"
            "linkGeneration"
            "agenix"
            "disableAgenixLaunchdRestartLoop"
          ];
          before = [ ];
          data = "${config.codex.configSeedExecutable}";
        };
      };
    };
  };
}

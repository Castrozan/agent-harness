{ profileDirectory }:
{
  pkgs,
  config,
  lib,
  ...
}:
let
  loaders = import ./plugin-loaders { inherit pkgs; };
  hookScripts = import ../../hooks/flat-hook-scripts-directory.nix { inherit pkgs lib; };
  loopGuard = import ./plugin-loaders/loop-guard.nix { inherit pkgs loaders; };
in
{
  imports = [ ../../agent-instructions/production-plugin/home-manager.nix ];

  home.file = {
    "${profileDirectory}/plugins/dotfiles".source = "${config.agentPlugins.bundle}/plugin";
    "${profileDirectory}/extensions/agent-plugins".source = "${loaders}/node_modules/pi-agent-plugins";
    "${profileDirectory}/extensions/mcp-adapter".source = "${loaders}/node_modules/pi-mcp-adapter";
    "${profileDirectory}/extensions/loop-guard".source = loopGuard;
    "${profileDirectory}/extensions/commit-gate.js".source =
      pkgs.replaceVars ./extensions/commit-gate.js
        { hookRunnerPath = "${hookScripts}/run-hook"; };
    "${profileDirectory}/extensions/bash-output-recovery.js".source =
      config.lib.file.mkOutOfStoreSymlink (pkgs.liveCheckoutPath ./extensions/bash-output-recovery.js);
    "${profileDirectory}/extensions/wellkept.js".source = config.lib.file.mkOutOfStoreSymlink (
      pkgs.liveCheckoutPath ./extensions/wellkept.js
    );
    "${profileDirectory}/extensions/session-decline.js".source = config.lib.file.mkOutOfStoreSymlink (
      pkgs.liveCheckoutPath ./extensions/session-decline.js
    );
  };
  home.activation."registerProductionPiPlugin-${profileDirectory}" =
    lib.hm.dag.entryAfter [ "linkGeneration" ]
      ''
        PI_AGENT_DIR=${lib.escapeShellArg "${config.home.homeDirectory}/${profileDirectory}"} \
        PI_CODING_AGENT_DIR=${lib.escapeShellArg "${config.home.homeDirectory}/${profileDirectory}"} \
        ${pkgs.nodejs_22}/bin/node ${pkgs.liveCheckoutPath ./scripts/register-managed-plugin.mjs} \
          ${loaders}/node_modules \
          ${config.agentPlugins.bundle}/plugin
      '';
}

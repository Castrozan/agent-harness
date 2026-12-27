{
  config,
  lib,
  pkgs,
  ...
}:
let
  declaredSettings = "${config.home.homeDirectory}/.claude/settings.json.nix-source";
in
{
  home.activation.updateEnabledClaudePlugins = {
    after = [ "seedClaudeSettingsAsMutableFile" ];
    before = [ ];
    data = pkgs.runWhenChanged {
      name = "claude-plugin-updates";
      observedState = ''${pkgs.coreutils}/bin/date +%F; ${pkgs.coreutils}/bin/cat ${pkgs.liveCheckoutPath ./update_enabled_plugins.py}; ${pkgs.jq}/bin/jq -c .enabledPlugins "${declaredSettings}"'';
      text = ''
        PATH="${config.claude.unwrappedPackage}/bin:$PATH" \
          ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ./update_enabled_plugins.py} \
          ${lib.escapeShellArg declaredSettings}
      '';
    };
  };
}

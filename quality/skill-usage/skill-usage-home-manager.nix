{
  pkgs,
  lib,
  config,
  hostname,
  ...
}:
let
  skillUsage = pkgs.writeShellScriptBin "skill-usage" ''
    export PATH=${lib.makeBinPath [ pkgs.ripgrep ]}:$PATH
    exec ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ./skill_usage.py} \
      --plugin-root ${config.agentPlugins.bundle}/plugin \
      --machine-name ${lib.escapeShellArg hostname} \
      "$@"
  '';
in
{
  imports = [ ../../agent-instructions/production-plugin/home-manager.nix ];

  home.packages = [ skillUsage ];
}

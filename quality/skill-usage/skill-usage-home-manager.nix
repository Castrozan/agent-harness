{
  pkgs,
  lib,
  config,
  ...
}:
let
  skillUsageSource = lib.fileset.toSource {
    root = ./.;
    fileset = lib.fileset.fileFilter (file: file.hasExt "py") ./.;
  };

  skillUsage = pkgs.writeShellScriptBin "skill-usage" ''
    export PATH=${lib.makeBinPath [ pkgs.ripgrep ]}:$PATH
    exec ${pkgs.python312}/bin/python3 ${skillUsageSource}/skill_usage.py \
      --plugin-root ${config.agentPlugins.bundle}/plugin \
      "$@"
  '';
in
{
  imports = [ ../../agent-instructions/production-plugin/home-manager.nix ];

  home.packages = [ skillUsage ];
}

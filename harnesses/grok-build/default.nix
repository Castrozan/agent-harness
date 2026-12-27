{
  pkgs,
  lib,
  config,
  hostname ? "",
  ...
}:
let
  grokBuildPackage = pkgs.callPackage ./package.nix { };
  folderScopeEnvironment = import ../folder-scoped-tools/environment.nix {
    inherit pkgs lib hostname;
  };
  launcherPython = pkgs.python312.withPackages (pythonPackages: [ pythonPackages.tomli-w ]);
  folderScopedGrok = pkgs.writeShellApplication {
    name = "grok";
    bashOptions = [ ];
    runtimeEnv = folderScopeEnvironment // {
      GROK_LAUNCHER_BINARY = lib.getExe grokBuildPackage;
      GROK_LAUNCHER_PYTHON = "${launcherPython}/bin/python3";
    };
    text = ''exec ${pkgs.bash}/bin/bash ${pkgs.liveCheckoutPath ./scripts/launch-grok.sh} "$@"'';
  };
in
{
  imports = [
    ./config.nix
    ./global-instructions.nix
    ./plugins.nix
    ./private.nix
  ];

  options.grokBuild.package = lib.mkOption {
    type = lib.types.package;
    default = grokBuildPackage;
    readOnly = true;
    description = "The packaged Grok Build CLI binary.";
  };

  config.home.packages = [
    (if folderScopeEnvironment == { } then config.grokBuild.package else folderScopedGrok)
  ];
}

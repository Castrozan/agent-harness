{
  pkgs,
  lib,
  config,
  ...
}:
let
  grokBuildPackage = pkgs.callPackage ./package.nix { };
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

  config.home.packages = [ config.grokBuild.package ];
}

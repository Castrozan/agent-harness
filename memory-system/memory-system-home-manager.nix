{ inputs, pkgs, ... }:
let
  packages = inputs.memory-system.packages.${pkgs.stdenv.hostPlatform.system};
in
{
  home.packages = [
    packages.default
    packages.memex
  ];
}

{ pkgs, ... }:
let
  machinesRegistryPath = ../../../private-configuration/machines.nix;
in
{
  clawde = {
    machinesRegistry =
      if builtins.pathExists machinesRegistryPath then import machinesRegistryPath else { };

    multiplexer = if pkgs.stdenv.hostPlatform.isDarwin then "rex" else "herdr";
  };
}

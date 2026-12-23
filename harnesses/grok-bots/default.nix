{
  pkgs,
  inputs,
  lib,
  ...
}:
let
  sharedLibrary = import ./shared-library.nix { inherit pkgs inputs; };
in
{
  options.grokBots.sharedLibrary = lib.mkOption {
    type = lib.types.package;
    default = sharedLibrary.package;
    readOnly = true;
    description = "Shared Grok Bot library: AGENTS.md from the canonical core rules plus every canonical skill.";
  };

  config.home.file.".local/share/grok-bots/shared".source = sharedLibrary.package;
}

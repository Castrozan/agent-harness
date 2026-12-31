{
  pkgs,
  lib,
  ...
}:
let
  agentHookScripts = import ../../flat-hook-scripts-directory.nix {
    inherit pkgs lib;
  };
in
{
  home.file.".claude/hooks".source = agentHookScripts;
}

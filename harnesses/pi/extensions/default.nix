{ pkgs, lib }:
let
  scripts = import ../../../hooks/flat-hook-scripts-directory.nix { inherit pkgs lib; };
  piHookDispatcher = pkgs.writeShellScript "pi-human-facing-reply-hook-dispatcher" ''
    exec ${scripts}/run-hook stop-dispatcher --surface=pi
  '';
  piSessionStartDispatcher = pkgs.writeShellScript "pi-wellput-session-start" ''
    exec ${scripts}/run-hook session-start-dispatcher --surface=pi
  '';
in
pkgs.replaceVars ./human-facing-reply-guard.js {
  inherit piHookDispatcher piSessionStartDispatcher;
}

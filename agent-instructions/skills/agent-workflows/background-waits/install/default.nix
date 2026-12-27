{ pkgs }:
let
  waitGuardModules = pkgs.liveCheckoutPath ../../../../../hooks/runtime/pre-tool-use/common;
in
{
  packages = pkgs.lib.optional pkgs.stdenv.isLinux pkgs.inotify-tools ++ [
    (pkgs.writeShellScriptBin "background-wait-tracker" ''
      export PYTHONPATH="${pkgs.liveCheckoutPath ../scripts}:${waitGuardModules}''${PYTHONPATH:+:$PYTHONPATH}"
      exec ${pkgs.python312}/bin/python3 -m background_wait_tracker "$@"
    '')
    (pkgs.writeShellScriptBin "wait-for-event" ''
      export PATH="${pkgs.coreutils}/bin''${PATH:+:$PATH}"
      export PYTHONPATH="${pkgs.liveCheckoutPath ../scripts}''${PYTHONPATH:+:$PYTHONPATH}"
      exec ${pkgs.python312}/bin/python3 -m wait_for_event "$@"
    '')
  ];
}

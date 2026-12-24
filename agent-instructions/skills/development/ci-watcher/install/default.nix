{ pkgs }:
let
  watcherCommand =
    name: module:
    pkgs.writeShellScriptBin name ''
      export PATH="${pkgs.git}/bin:${pkgs.openssh}/bin:${pkgs.gh}/bin:${pkgs.glab}/bin:''${PATH:+:$PATH}"
      export PYTHONPATH="${../scripts}:${../../forge/scripts}''${PYTHONPATH:+:$PYTHONPATH}"
      exec ${pkgs.python312}/bin/python3 -m ${module} "$@"
    '';
in
{
  packages = [
    (watcherCommand "ci-watcher" "ci_watcher")
    (watcherCommand "change-watcher" "ci_watcher.change")
  ];
}

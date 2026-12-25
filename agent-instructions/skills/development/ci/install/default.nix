{ pkgs }:
let
  continuousIntegrationCommand =
    name: module: runtimePackages:
    pkgs.writeShellScriptBin name ''
      export PATH="${
        pkgs.lib.makeBinPath (
          [
            pkgs.git
            pkgs.openssh
            pkgs.gh
            pkgs.glab
          ]
          ++ runtimePackages
        )
      }''${PATH:+:$PATH}"
      export PYTHONPATH="${../scripts}:${../../forge/scripts}''${PYTHONPATH:+:$PYTHONPATH}"
      exec ${pkgs.python312}/bin/python3 -m ${module} "$@"
    '';
in
{
  packages = [
    (continuousIntegrationCommand "ci-watcher" "ci_watcher" [ ])
    (continuousIntegrationCommand "change-watcher" "ci_watcher.change" [ ])
    (continuousIntegrationCommand "ci-audit" "ci_audit" [
      pkgs.actionlint
      pkgs.zizmor
    ])
    pkgs.actionlint
    pkgs.zizmor
  ];
}

{
  pkgs,
  inputs,
  homeDir,
  nodejs,
  chromePackage,
}:
let
  chromeDevtoolsCli = import "${inputs.chrome-devtools-toolkit}/chrome-devtools-cli.nix" {
    inherit
      pkgs
      homeDir
      nodejs
      chromePackage
      ;
  };
  opencli = import ./opencli-jobs.nix { inherit pkgs nodejs inputs; };
in
{
  inherit chromeDevtoolsCli;
  packages = [
    chromeDevtoolsCli
    (pkgs.writeShellScriptBin "browser-task" ''
      exec ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ../scripts/browser_task.py} "$@"
    '')
  ]
  ++ pkgs.lib.optionals pkgs.stdenv.isDarwin [
    (pkgs.writeShellScriptBin "chrome-profile" ''
      exec ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ../scripts/chrome_profile.py} "$@"
    '')
  ]
  ++ opencli.packages;
}

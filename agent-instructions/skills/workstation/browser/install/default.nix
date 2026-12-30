{
  pkgs,
  homeDir,
  nodejs,
  chromePackage,
}:
let
  headlessChromePackage =
    import ../../../../../../machine-configuration/browsers/chrome/hidden-browser-package.nix
      { inherit pkgs chromePackage; };
  chromeDevtoolsCli = import ../../../../../../tools/chrome-devtools-toolkit/chrome-devtools-cli.nix {
    inherit
      pkgs
      homeDir
      nodejs
      chromePackage
      headlessChromePackage
      ;
  };
  opencli = import ./opencli-jobs.nix { inherit pkgs nodejs; };
in
{
  inherit chromeDevtoolsCli;
  packages = [
    chromeDevtoolsCli
    chromeDevtoolsCli.hiddenBrowser
    (pkgs.writeShellScriptBin "browser-task" ''
      exec ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ../scripts/browser_task.py} "$@"
    '')
  ]
  ++ pkgs.lib.optionals pkgs.stdenv.isDarwin [
    headlessChromePackage
    (pkgs.writeShellScriptBin "chrome-profile" ''
      exec ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ../scripts/chrome_profile.py} "$@"
    '')
  ]
  ++ opencli.packages;
}

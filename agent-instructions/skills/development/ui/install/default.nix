{
  pkgs,
  chromePackage,
}:
let
  chromeExecutable =
    if pkgs.stdenv.hostPlatform.isDarwin then
      "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    else
      pkgs.lib.getExe chromePackage;

  python = pkgs.python312.withPackages (packages: [ packages.playwright ]);

  axeCore = pkgs.fetchzip {
    url = "https://registry.npmjs.org/axe-core/-/axe-core-4.14.1.tgz";
    hash = "sha256-tQAUrNS7wjTaawUcHiSxFmRl7GkJ9vr2740iiTtdIBk=";
  };
in
{
  packages = [
    (pkgs.writeShellScriptBin "ui-look" ''
      export UI_LOOK_CHROME=${pkgs.lib.escapeShellArg chromeExecutable}
      export UI_LOOK_AXE_SCRIPT=${axeCore}/axe.min.js
      exec ${python}/bin/python3 ${pkgs.liveCheckoutPath ../scripts/ui_look.py} "$@"
    '')
  ];
}

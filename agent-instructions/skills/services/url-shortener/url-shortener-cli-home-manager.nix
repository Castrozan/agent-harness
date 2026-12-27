{ pkgs, ... }:
{
  home.packages = [
    (pkgs.writeShellScriptBin "shorten-url" ''
      exec ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ./scripts/shorten_url.py} "$@"
    '')
  ];
}

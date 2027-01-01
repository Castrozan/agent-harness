{ pkgs, ... }:
let
  handedBackWork = pkgs.writeShellScriptBin "handed-back-work" ''
    exec ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ./handed_back_work.py} "$@"
  '';
in
{
  home.packages = [ handedBackWork ];
}

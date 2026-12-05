{ lib, pkgs, ... }:
lib.mkIf pkgs.stdenv.isLinux {
  systemd.user.tmpfiles.rules = [ "e %T/claude-%U - - - bmBM:7d" ];
}

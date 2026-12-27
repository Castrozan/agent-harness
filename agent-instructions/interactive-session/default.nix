{ pkgs, lib }:
{ joinedPath, sources }:
let
  sourcePath = source: if builtins.isPath source then pkgs.liveCheckoutPath source else "${source}";
  runtimeTools = lib.makeBinPath [
    pkgs.coreutils
    pkgs.diffutils
    pkgs.gnused
  ];
in
{
  inherit joinedPath;

  refresh = pkgs.writeShellScript "refresh-interactive-instructions" ''
    export PATH=${runtimeTools}
    exec ${pkgs.bash}/bin/bash ${pkgs.liveCheckoutPath ./join_instructions.sh} \
      ${lib.escapeShellArgs ([ joinedPath ] ++ map sourcePath sources)}
  '';
}

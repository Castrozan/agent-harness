{ pkgs }:
let
  clot = import ./clot-package.nix { inherit pkgs; };
  windowRecording = pkgs.writeShellScriptBin "window-recording" ''
    export PATH="${
      pkgs.lib.makeBinPath [
        clot
        pkgs.coreutils
      ]
    }''${PATH:+:$PATH}"
    exec ${pkgs.python312}/bin/python3 ${../scripts/window_recording.py} "$@"
  '';
in
{
  packages =
    if pkgs.stdenv.hostPlatform.isDarwin then
      [
        (import ./computer-use-mcp-package.nix { inherit pkgs; })
        clot
        windowRecording
      ]
    else
      [ (import ./hypruse-package.nix { inherit pkgs; }) ];
}

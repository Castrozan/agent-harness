{ pkgs, inputs }:
let
  clot = import ./clot-package.nix { inherit pkgs; };
  windowRecording = pkgs.writeShellScriptBin "window-recording" ''
    export PATH="${
      pkgs.lib.makeBinPath [
        clot
        pkgs.coreutils
      ]
    }''${PATH:+:$PATH}"
    export PYTHONPATH="${pkgs.liveCheckoutPath ../scripts}''${PYTHONPATH:+:$PYTHONPATH}"
    exec ${pkgs.python312}/bin/python3 -m window_recording "$@"
  '';
in
{
  packages =
    if pkgs.stdenv.hostPlatform.isDarwin then
      [
        (import ./computer-use-package.nix { inherit pkgs inputs; })
        clot
        windowRecording
      ]
    else
      [ (import ./hypruse-package.nix { inherit pkgs; }) ];
}

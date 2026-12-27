{ pkgs, inputs }:
let
  desktopComputerUse =
    pkgs.lib.head
      (import ../skills/workstation/desktop/install { inherit pkgs inputs; }).packages;
in
pkgs.lib.optionalAttrs pkgs.stdenv.hostPlatform.isDarwin {
  desktop-computer-use = {
    type = "stdio";
    command = pkgs.lib.getExe desktopComputerUse;
    args = [
      "mcp"
      "--mode"
      "full"
    ];
  };
}

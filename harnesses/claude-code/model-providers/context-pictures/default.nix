{
  pkgs,
  lib,
  config,
  ...
}:
let
  pxpipePackage = import ./pxpipe-package.nix { inherit pkgs lib; };

  proxyStartupTimeoutSeconds = 30;

  claudePxpipeLauncher = pkgs.writeShellApplication {
    name = "claude-pxpipe";
    bashOptions = [ ];
    runtimeEnv = {
      CLAUDE_PXPIPE_PROXY_BINARY = lib.getExe pxpipePackage;
      CLAUDE_PXPIPE_CLAUDE_BINARY = "${config.claude.package}/bin/claude";
      CLAUDE_PXPIPE_PROXY_STARTUP_TIMEOUT_SECONDS = toString proxyStartupTimeoutSeconds;
    };
    text = ''
      exec ${pkgs.python312}/bin/python3 ${./scripts}/claude_pxpipe.py "$@"
    '';
  };
in
{
  home.packages = [ claudePxpipeLauncher ];
}

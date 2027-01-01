{
  config,
  lib,
  pkgs,
  ...
}:
let
  rebuildSafeLaunchAgentLibrary =
    import ../../../machine-configuration/operating-system/launchd/rebuild-safe-launch-agent-library.nix
      { inherit config lib pkgs; };
  logPath = "${config.home.homeDirectory}/Library/Logs/rex-servant-names.log";
  pythonPath = lib.concatStringsSep ":" [
    "${../../harnesses/clawde/scripts}"
    "${../../servants}"
    "${../../hooks/runtime/common}"
  ];
  rexServantNames = pkgs.writeShellScriptBin "rex-servant-names" ''
    export PATH="${config.home.profileDirectory}/bin:$PATH"
    export PYTHONPATH=${pythonPath}
    exec ${pkgs.python312}/bin/python3 ${./.}/keep_servant_names.py
  '';
in
lib.mkMerge [
  (lib.mkIf pkgs.stdenv.hostPlatform.isDarwin (
    rebuildSafeLaunchAgentLibrary.mkRebuildSafeLaunchAgent {
      name = "rex-servant-names";
      label = "com.dotfiles.rex-servant-names";
      package = rexServantNames;
      executableName = "rex-servant-names";
      restartWhenPackageChanges = true;
      serviceConfig = {
        KeepAlive = true;
        RunAtLoad = true;
        StandardOutPath = logPath;
        StandardErrorPath = logPath;
      };
    }
  ))
  (lib.mkIf pkgs.stdenv.hostPlatform.isLinux {
    systemd.user.services.rex-servant-names = {
      Unit = {
        Description = "Name Rex tabs and panes after their Servant";
        Wants = [ "rex.service" ];
        After = [ "rex.service" ];
      };
      Service = {
        ExecStart = "${rexServantNames}/bin/rex-servant-names";
        Restart = "always";
        RestartSec = 5;
      };
      Install.WantedBy = [ "default.target" ];
    };
  })
]

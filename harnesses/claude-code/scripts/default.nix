{
  pkgs,
  lib,
  ...
}:
let
  claudeUpdateVersionScript = pkgs.writeShellScriptBin "claude-update-version" ''
    export PATH="${pkgs.nix}/bin:${pkgs.git}/bin:$PATH"
    exec ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ./claude-update-version} "$@"
  '';
  launchCommandDetachedIntoNewSessionScript = pkgs.writeShellScriptBin "launch-command-detached-into-new-session" ''
    exec ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ./launch-command-detached-into-new-session} "$@"
  '';
  notifyClaudeTurnEndedWithFocusActionScript = pkgs.writeShellScriptBin "notify-claude-turn-ended-with-focus-action" ''
    export PATH="${pkgs.hyprland}/bin:${pkgs.libnotify}/bin:${pkgs.jq}/bin:${pkgs.procps}/bin:${pkgs.coreutils}/bin:$PATH"
    exec ${pkgs.bash}/bin/bash ${pkgs.liveCheckoutPath ./notify-claude-turn-ended-with-focus-action} "$@"
  '';
in
{
  home.packages = [
    claudeUpdateVersionScript
    launchCommandDetachedIntoNewSessionScript
  ]
  ++ lib.optionals pkgs.stdenv.hostPlatform.isLinux [
    notifyClaudeTurnEndedWithFocusActionScript
  ];
}

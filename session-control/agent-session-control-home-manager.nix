{
  pkgs,
  inputs,
  lib,
  ...
}:
let
  herdrPackage = inputs.herdr.packages.${pkgs.stdenv.hostPlatform.system}.default;
  herdrClientPackage =
    (import ../../machine-configuration/terminal/workspace-manager/herdr/herdr-client-package.nix {
      inherit pkgs herdrPackage;
    }).package;
  agentSessionRestartPreflight = pkgs.writeShellApplication {
    name = "agent-session-restart-preflight";
    runtimeInputs = [ pkgs.python3 ];
    text = ''
      exec python3 ${pkgs.liveCheckoutPath ./agent-session-restart-preflight.py} "$@"
    '';
  };
  launchCommandDetachedIntoNewSession = pkgs.writeShellApplication {
    name = "launch-command-detached-into-new-session";
    runtimeInputs = [ pkgs.python3 ];
    text = ''
      exec python3 ${pkgs.liveCheckoutPath ../harnesses/claude-code/scripts/launch-command-detached-into-new-session} "$@"
    '';
  };
  agentSessionCompactWhenIdle = pkgs.writeShellApplication {
    name = "agent-session-compact-when-idle";
    runtimeInputs = [ herdrClientPackage ];
    text = ''
      exec ${pkgs.bash}/bin/bash -euo pipefail ${pkgs.liveCheckoutPath ./agent-session-compact-when-idle} "$@"
    '';
  };
  agentSessionRexPaneScripts = pkgs.runCommandLocal "agent-session-rex-pane-scripts" { } ''
    mkdir -p "$out/agent_session"
    cp ${./agent-session-rex-pane.py} "$out/agent-session-rex-pane.py"
    cp ${./agent_session}/codex_command_line.py ${./agent_session}/effort.py ${./agent_session}/harness.py ${./agent_session}/processes.py ${./agent_session}/rex_*.py "$out/agent_session/"
    ${pkgs.python312}/bin/python3 -E -s -B "$out/agent-session-rex-pane.py" >/dev/null 2>&1 || [ "$?" -eq 2 ]
  '';
  agentSessionRexPane = pkgs.writeShellApplication {
    name = "agent-session-rex-pane";
    runtimeInputs = [ agentSessionRestartPreflight ];
    text = ''
      exec ${pkgs.python312}/bin/python3 -E -s -B ${agentSessionRexPaneScripts}/agent-session-rex-pane.py "$@"
    '';
  };
in
{
  home.packages = [
    (pkgs.writeShellApplication {
      name = "agent-session";
      runtimeInputs = [
        pkgs.python312
        launchCommandDetachedIntoNewSession
        agentSessionRestartPreflight
        agentSessionRexPane
      ]
      ++ lib.optionals pkgs.stdenv.hostPlatform.isLinux [
        agentSessionCompactWhenIdle
        herdrClientPackage
      ];
      text = ''
        exec ${pkgs.bash}/bin/bash -euo pipefail ${pkgs.liveCheckoutPath ./agent-session} "$@"
      '';
    })
  ];
}

{ pkgs, ... }:
let
  sessionLatencySource = ../../agent-instructions/skills/agent-workflows/agent-harness/scripts/session_latency;

  sessionLatency = pkgs.writeShellScriptBin "session-latency" ''
    exec ${pkgs.python312}/bin/python ${sessionLatencySource}/main.py "$@"
  '';
in
{
  home.packages = [ sessionLatency ];
}

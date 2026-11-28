{ pkgs, inputs, ... }:
let
  agentEvals = inputs.agent-evals.packages.${pkgs.stdenv.hostPlatform.system}.default;
  dotfilesEvals = pkgs.writeShellScriptBin "dotfiles-evals" ''
    unset AGENT_EVALS_CONFIG
    exec ${pkgs.lib.getExe agentEvals} "$@"
  '';
in
{
  home.packages = [
    agentEvals
    dotfilesEvals
  ];
}

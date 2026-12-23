{ lib, ... }:
let
  privateAgentsDir = ../../../private-configuration/agent-harness/claude/agents;
  privateAgentFiles =
    if builtins.pathExists privateAgentsDir then
      builtins.filter (name: lib.hasSuffix ".md" name && name != ".gitkeep") (
        builtins.attrNames (builtins.readDir privateAgentsDir)
      )
    else
      [ ];
  privateAgentSymlinks = builtins.listToAttrs (
    map (filename: {
      name = ".grok/agents/${filename}";
      value = {
        source = "${privateAgentsDir}/${filename}";
      };
    }) privateAgentFiles
  );
in
{
  home.file = privateAgentSymlinks;
}

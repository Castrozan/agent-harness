{
  config,
  lib,
  ...
}:
let
  canonicalSubagentFileNames = builtins.attrNames (
    lib.filterAttrs (fileName: fileType: fileType == "regular" && lib.hasSuffix ".md" fileName) (
      builtins.readDir ../../agent-instructions/rulesync/sources/subagents
    )
  );
  canonicalSubagentLinks = builtins.listToAttrs (
    map (fileName: {
      name = ".grok/agents/${fileName}";
      value = {
        source = "${config.agentPlugins.bundle}/plugin/agents/${fileName}";
      };
    }) canonicalSubagentFileNames
  );
in
{
  imports = [ ../../agent-instructions/production-plugin/home-manager.nix ];

  home.file = canonicalSubagentLinks;
}

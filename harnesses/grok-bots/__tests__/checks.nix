{
  helpers,
  pkgs,
  lib,
  self,
  inputs,
  ...
}:
let
  inherit (helpers) mkEvalCheck;
  sharedLibrary = import ../shared-library.nix { inherit pkgs inputs; };
  coreRules = ../../../agent-instructions/core-rules/core.md;
  committedAgentsFile = ../shared/AGENTS.md;

  cfg = helpers.homeManagerTestConfigurationForEvaluatingSystem [
    self.homeManagerModules.grok-bots
  ];

  builtLibrary = cfg.home.file.".local/share/grok-bots/shared".source;

  skillArtifactsMatchTheirSources = lib.concatMapStringsSep "\n" (name: ''
    diff -r --exclude=__pycache__ ${lib.escapeShellArg "${sharedLibrary.skillDirectoryByName.${name}}"} ${builtLibrary}/skills/${name}
  '') sharedLibrary.skillNames;
in
{
  grok-bots-shared-agents-matches-core-rules =
    mkEvalCheck "grok-bots-shared-agents-matches-core-rules"
      (builtins.readFile committedAgentsFile == builtins.readFile coreRules)
      "harnesses/grok-bots/shared/AGENTS.md must be byte-identical to agent-instructions/core-rules/core.md; copy core.md over it after changing the core rules";

  grok-bots-module-deploys-shared-library = mkEvalCheck "grok-bots-module-deploys-shared-library" (
    builtins.hasAttr ".local/share/grok-bots/shared" cfg.home.file
    && toString cfg.grokBots.sharedLibrary == toString builtLibrary
  ) "grok-bots must deploy its shared library to ~/.local/share/grok-bots/shared";

  grok-bots-shared-library-artifacts =
    pkgs.runCommand "check-grok-bots-shared-library-artifacts"
      { nativeBuildInputs = [ pkgs.diffutils ]; }
      ''
        cmp ${coreRules} ${builtLibrary}/AGENTS.md
        cmp ${committedAgentsFile} ${builtLibrary}/AGENTS.md
        expected=${lib.escapeShellArg (lib.concatStringsSep "\n" (lib.sort lib.lessThan sharedLibrary.skillNames))}
        actual=$(ls ${builtLibrary}/skills | sort)
        test "$expected" = "$actual"
        ${skillArtifactsMatchTheirSources}
        touch "$out"
      '';
}

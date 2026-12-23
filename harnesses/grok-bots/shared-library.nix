{ pkgs, inputs }:
let
  inherit (pkgs) lib;
  coreRules = ../../agent-instructions/core-rules/core.md;

  componentSkillSourceDirectoryByName =
    import ../../agent-instructions/interactive-skill-catalog/component-skills.nix
      {
        inherit inputs;
      };
  wellputSource = import ../../agent-instructions/wellput-plugin/upstream.nix { inherit pkgs; };

  publicSkillSourceDirectories = [
    ../../agent-instructions/skills/agent-workflows
    ../../agent-instructions/skills/development
    ../../agent-instructions/skills/knowledge
    ../../agent-instructions/skills/media
    ../../agent-instructions/skills/services
    ../../agent-instructions/skills/workstation
    ../../agent-instructions/skills/writing
  ];

  skillNamesIn =
    directory:
    builtins.filter (name: builtins.pathExists (directory + "/${name}/SKILL.md")) (
      builtins.attrNames (builtins.readDir directory)
    );

  authoredSkillDirectoryByName = builtins.foldl' (
    directories: directory:
    directories
    // builtins.listToAttrs (
      map (name: {
        inherit name;
        value = directory + "/${name}";
      }) (skillNamesIn directory)
    )
  ) { } publicSkillSourceDirectories;

  skillDirectoryByName =
    authoredSkillDirectoryByName
    // componentSkillSourceDirectoryByName
    // {
      wellput = "${wellputSource}/skills/wellput";
    };

  skillNames = builtins.attrNames skillDirectoryByName;

  skillCopies = lib.concatMapStringsSep "\n" (name: ''
    cp -R ${lib.escapeShellArg "${skillDirectoryByName.${name}}"} "$out/skills/${name}"
    chmod -R u+w "$out/skills/${name}"
  '') skillNames;
in
{
  inherit skillDirectoryByName skillNames;

  package = pkgs.runCommand "grok-bots-shared-library" { } ''
    mkdir -p "$out/skills"
    cp ${coreRules} "$out/AGENTS.md"
    ${skillCopies}
  '';
}

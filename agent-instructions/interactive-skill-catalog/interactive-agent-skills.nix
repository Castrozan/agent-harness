{
  hostname,
  pkgs,
  componentSkillSourceDirectoryByName,
}:
let
  skillSetBuilders = import ./skill-set-builders.nix {
    inherit
      hostname
      pkgs
      defaultInteractiveSkillNames
      componentSkillSourceDirectoryByName
      ;
  };

  inherit (skillSetBuilders)
    allSkillNames
    privateSkillNames
    skillSourceDirectoryByName
    deployedSkillDirectory
    deploymentDestinations
    ;

  defaultInteractiveSkillNames = [
    "agent-session"
    "architecture"
    "browser"
    "coding"
    "forge"
    "humanize"
    "instructions"
    "orchestrate"
    "research"
  ];

  dotfilesRepoSkillNames = [
    "agent-harness"
    "nix"
  ];

  indexedSkillHints = {
    agent-api = " (sub-agents and swarms on any model or harness, voices, images, films, transcripts, downloads, compute)";
    deliver = " (goals, cron prompts)";
    herdr = " (chise's old panes)";
    process-design = " (agent pipelines)";
    ui = " (design screens)";
  };

  privateIndexedSkillNamesFile =
    ../../../private-configuration/machines + "/${hostname}/indexed-skill-names.nix";

  privateIndexedSkillNames =
    if builtins.pathExists privateIndexedSkillNamesFile then
      import privateIndexedSkillNamesFile
    else
      [ ];

  uninjectedSkillNames = builtins.filter (
    skillName: !(builtins.elem skillName privateIndexedSkillNames)
  ) privateSkillNames;

  skillNamesOffTheGlobalSurface = dotfilesRepoSkillNames ++ uninjectedSkillNames;

  effectiveInteractiveSkillNames =
    {
      add ? [ ],
      remove ? [ ],
    }:
    builtins.filter (skillName: !(builtins.elem skillName remove)) (
      defaultInteractiveSkillNames ++ add
    );

  reachableSkillNames = builtins.filter (
    skillName: !(builtins.elem skillName skillNamesOffTheGlobalSurface)
  ) allSkillNames;

  indexedSkillNamesFor =
    interactiveSkillNames:
    builtins.filter (skillName: !(builtins.elem skillName interactiveSkillNames)) reachableSkillNames;

  frontmatterDescriptionFrom =
    skillMarkdownContent:
    let
      startsWithFrontmatterDelimiter = builtins.substring 0 4 skillMarkdownContent == "---\n";
      frontmatterBlock =
        if startsWithFrontmatterDelimiter then
          builtins.elemAt (builtins.split "---\n" skillMarkdownContent) 2
        else
          "";
      splitOnDescriptionMarker = builtins.split "description: " frontmatterBlock;
    in
    if builtins.length splitOnDescriptionMarker >= 3 then
      let
        description = builtins.elemAt (builtins.split "\n" (builtins.elemAt splitOnDescriptionMarker 2)) 0;
      in
      if builtins.substring 0 1 description == "\"" then builtins.fromJSON description else description
    else
      "";

  readSkillDescription =
    skillName:
    frontmatterDescriptionFrom (
      builtins.readFile (skillSourceDirectoryByName.${skillName} + "/SKILL.md")
    );

  installedSkillFile = skillName: "~/.claude/skills/dotfiles/library/skills/${skillName}/SKILL.md";

  renderAllSkillsIndexSkill =
    interactiveSkillNames:
    let
      indexedSkillNames = indexedSkillNamesFor interactiveSkillNames;
      commaSeparatedIndexedSkillNames = builtins.concatStringsSep ", " (
        map (skillName: skillName + (indexedSkillHints.${skillName} or "")) indexedSkillNames
      );
      description = "More skills, read directly at ${installedSkillFile "NAME"}, ${commaSeparatedIndexedSkillNames}";
      renderIndexedSkill =
        skillName: "[${skillName}](${installedSkillFile skillName}): ${readSkillDescription skillName}";
      indexedSkillNamesByCategory = builtins.groupBy (
        skillName:
        baseNameOf (
          dirOf (builtins.unsafeDiscardStringContext (toString skillSourceDirectoryByName.${skillName}))
        )
      ) indexedSkillNames;
      renderedIndexSections = builtins.concatStringsSep "\n\n" (
        builtins.attrValues (
          builtins.mapAttrs (
            category: skillNames:
            "### Index: ${category}\n\n" + builtins.concatStringsSep "\n\n" (map renderIndexedSkill skillNames)
          ) indexedSkillNamesByCategory
        )
      );
    in
    {
      inherit
        description
        indexedSkillNames
        ;
      body = "### Use\n\nRead the linked file of the skill you need and follow it.\n\n${renderedIndexSections}";
    };
in
{
  inherit
    allSkillNames
    skillSourceDirectoryByName
    deployedSkillDirectory
    deploymentDestinations
    defaultInteractiveSkillNames
    dotfilesRepoSkillNames
    uninjectedSkillNames
    reachableSkillNames
    effectiveInteractiveSkillNames
    indexedSkillNamesFor
    readSkillDescription
    renderAllSkillsIndexSkill
    ;
}

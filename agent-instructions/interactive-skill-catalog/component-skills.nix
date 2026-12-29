{ inputs }:
let
  skillPackages = [
    inputs.avatar
    inputs.clawde
    inputs.home-assistant
    inputs.memory-system
    ../../../tools/read-it-later
    ../../../tools/wellkept
  ];

  packagesWithHooksWiredByTheHarnesses = [ ../../../tools/wellkept ];

  unsupportedComponents = [
    ".mcp.json"
    "agents"
    "commands"
    "hooks"
    "mcp.json"
  ];

  unsupportedComponentsIn =
    package:
    builtins.filter (
      component:
      builtins.pathExists (package + "/${component}")
      && !(component == "hooks" && builtins.elem package packagesWithHooksWiredByTheHarnesses)
    ) unsupportedComponents;

  skillsShippedBy =
    package:
    if !(builtins.pathExists (package + "/plugin.json")) then
      throw "${package} ships skills without a plugin.json at its root"
    else if unsupportedComponentsIn package != [ ] then
      throw "${package} ships ${builtins.concatStringsSep ", " (unsupportedComponentsIn package)}, which this list does not deploy"
    else
      map
        (skillName: {
          name = skillName;
          value = (package + "/skills/${skillName}");
        })
        (
          builtins.filter (skillName: builtins.pathExists (package + "/skills/${skillName}/SKILL.md")) (
            builtins.attrNames (builtins.readDir (package + "/skills"))
          )
        );

  shippedSkills = builtins.concatMap skillsShippedBy skillPackages;
  skillSourceDirectoryByName = builtins.listToAttrs shippedSkills;
in
if
  builtins.length shippedSkills != builtins.length (builtins.attrNames skillSourceDirectoryByName)
then
  throw "two repositories ship a skill with the same name: ${
    builtins.concatStringsSep ", " (map (skill: skill.name) shippedSkills)
  }"
else
  skillSourceDirectoryByName

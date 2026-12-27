{
  pkgs,
  inputs,
  lib,
  hostname,
  homeDirectory,
  chromePackage,
  componentSkillSourceDirectoryByName,
  isDarwin ? pkgs.stdenv.isDarwin,
}:
let
  wellputSource = import ../wellput-plugin/upstream.nix { inherit pkgs; };
  projection = import ../instruction-projection.nix { inherit pkgs; };
  chromeDevtoolsCli = import ../../../tools/chrome-devtools-toolkit/chrome-devtools-cli.nix {
    inherit pkgs chromePackage;
    homeDir = homeDirectory;
    nodejs = pkgs.nodejs_22;
  };
  skillCatalog = import ../interactive-skill-catalog/interactive-agent-skills.nix {
    inherit pkgs hostname componentSkillSourceDirectoryByName;
  };
  interactiveSkillNames = skillCatalog.effectiveInteractiveSkillNames { };
  skillPath =
    name:
    if builtins.elem name interactiveSkillNames then "skills/${name}" else "library/skills/${name}";
  destinations =
    builtins.listToAttrs (
      map (name: {
        name = builtins.unsafeDiscardStringContext (
          toString skillCatalog.skillSourceDirectoryByName.${name}
        );
        value = "/plugin/${skillPath name}";
      }) skillCatalog.allSkillNames
    )
    // {
      "${toString ../core-rules/core.md}" = "/plugin/skills/core/SKILL.md";
      "${toString ../interactive-communication.md}" = "/plugin/instructions/interactive.md";
    };
  runsFromCheckout =
    name:
    !(builtins.elem name [
      "wellput"
      "improve"
    ])
    && !(builtins.hasAttr name componentSkillSourceDirectoryByName);

  skillFrontmatter = name: description: ''
    ---
    name: ${name}
    description: ${builtins.toJSON description}
    ---
  '';

  skillEntries = map (
    name:
    if runsFromCheckout name then
      {
        name = "${skillPath name}/SKILL.md";
        path = pkgs.writeText "dotfiles-${name}-checkout-placeholder.md" (
          skillFrontmatter name (skillCatalog.readSkillDescription name)
        );
      }
    else
      {
        name = skillPath name;
        path = projection.skillDirectory {
          source = skillCatalog.skillSourceDirectoryByName.${name};
          deployed = "/plugin/${skillPath name}";
          inherit destinations;
        };
      }
  ) skillCatalog.allSkillNames;

  generatedSkill = name: description: body: {
    name = "skills/${name}/SKILL.md";
    path = projection.instructionText {
      name = "dotfiles-${name}-SKILL.md";
      deployed = "/plugin/skills/${name}/SKILL.md";
      inherit destinations;
      text = "${skillFrontmatter name description}\n${body}\n";
    };
  };
  allSkillsIndex = skillCatalog.renderAllSkillsIndexSkill interactiveSkillNames;
  artifactEntries =
    skillEntries
    ++ [
      (generatedSkill "core" "Display the canonical core agent instructions." (
        builtins.readFile ../core-rules/core.md
      ))
      (generatedSkill "all-skills" allSkillsIndex.description allSkillsIndex.body)
      {
        name = "instructions/core.md";
        path = ../core-rules/core.md;
      }
      {
        name = "instructions/interactive.md";
        path = projection.instructionFile {
          name = "dotfiles-interactive-instructions.md";
          sources = [ ../interactive-communication.md ];
          deployed = "/plugin/instructions/interactive.md";
          inherit destinations;
        };
      }
      {
        name = "native/wellput";
        path = wellputSource;
      }
      {
        name = "hooks";
        path = import ../../hooks/flat-hook-scripts-directory.nix { inherit pkgs lib; };
      }
      {
        name = "native/browser/chrome-devtools";
        path = "${chromeDevtoolsCli}/bin/chrome-devtools";
      }
      {
        name = "native/pi/human-facing-reply-guard.js";
        path = import ../../harnesses/pi/extensions { inherit pkgs lib; };
      }
      {
        name = "instructions/core-rules";
        path = ../core-rules;
      }
    ]
    ++ (import ./configuration-artifacts.nix {
      inherit
        pkgs
        lib
        hostname
        isDarwin
        ;
    })
    ++ (import ./mcp-artifacts.nix {
      inherit
        pkgs
        inputs
        lib
        ;
    });
in
{
  entries = artifactEntries;
  checkoutSkills = builtins.listToAttrs (
    map (name: {
      name = skillPath name;
      value = skillCatalog.skillSourceDirectoryByName.${name};
    }) (builtins.filter runsFromCheckout skillCatalog.allSkillNames)
  );
  discovery = {
    skills = interactiveSkillNames ++ [
      "core"
      "all-skills"
    ];
    indexedSkills = skillCatalog.indexedSkillNamesFor interactiveSkillNames;
    repositorySkills = skillCatalog.dotfilesRepoSkillNames;
  };
}

{
  pkgs,
  lib,
  config,
  ...
}:
let
  archon = import ./archon-package.nix { inherit pkgs lib; };

  skillsDirectory = ../agent-instructions/skills;

  compileBytecode = directory: ''
    ${pkgs.python312}/bin/python3 -m compileall -q ${directory}
  '';

  workflowScripts = pkgs.runCommandLocal "dotfiles-workflow-scripts" { } ''
    cp -r ${./scripts} "$out"
    chmod -R u+w "$out"
    ${compileBytecode "$out"}
  '';

  workflowDefinitionDirectories = {
    dotfiles-fix-loop = ./definitions/dotfiles-fix-loop;
    dotfiles-housekeeping = ./definitions/dotfiles-housekeeping;
    dotfiles-housekeeping-slice = ./definitions/dotfiles-housekeeping-slice;
    dotfiles-housekeeping-verify = ./definitions/dotfiles-housekeeping-verify;
    dotfiles-test-cut = ./definitions/dotfiles-test-cut;
    supervised-session = ./definitions/supervised-session;
    avatar-rust-analysis = ./definitions/avatar-rust-analysis;
    avatar-rust-analysis-topic = ./definitions/avatar-rust-analysis-topic;
    compose-page = skillsDirectory + "/writing/page-composer/workflow/compose-page";
    research-pulse = skillsDirectory + "/knowledge/research/workflow/research-pulse";
    research-pulse-fetch = skillsDirectory + "/knowledge/research/workflow/research-pulse-fetch";
  };

  installWorkflowDefinition = workflowName: definitionDirectory: ''
    cp -r ${definitionDirectory} "$out/${workflowName}"
    chmod -R u+w "$out/${workflowName}"
    find "$out/${workflowName}" -name '*.yaml' -exec sed -i \
      -e "s|@python@|${pkgs.python312}/bin/python3|g" \
      -e "s|@jq@|${pkgs.jq}/bin/jq|g" \
      -e "s|@instructionData@|${pkgs.python312}/bin/python3 ${workflowScripts}/instruction_data.py|g" \
      -e "s|@decide@|${pkgs.python312}/bin/python3 ${workflowScripts}/workflow_decision.py|g" \
      -e "s|@workflowDirectory@|$out/${workflowName}|g" {} +
  '';

  dotfilesWorkflowPack = pkgs.runCommand "dotfiles-archon-workflows" { } ''
    mkdir -p "$out"
    ${lib.concatStrings (lib.mapAttrsToList installWorkflowDefinition workflowDefinitionDirectories)}
    ${compileBytecode "$out"}
  '';

  inherit (import ./archon-configuration.nix { inherit pkgs lib config; })
    archonConfiguration
    providerRunConfigurations
    ;

  workflowRuntimePath = lib.makeBinPath [
    archon
    pkgs.git
    pkgs.nixfmt
    pkgs.ruff
  ];

  mkWorkflowCommand =
    {
      commandName,
      workflowName,
      argumentNames,
    }:
    pkgs.writeShellScriptBin commandName ''
      export PATH="${workflowRuntimePath}:$PATH"
      export DOTFILES_WORKFLOW_COMMAND="${commandName}"
      export DOTFILES_WORKFLOW_NAME="${workflowName}"
      export DOTFILES_WORKFLOW_ARGUMENTS="${lib.concatStringsSep " " argumentNames}"
      export DOTFILES_WORKFLOW_PROVIDER_CONFIGURATIONS=${lib.escapeShellArg (builtins.toJSON providerRunConfigurations)}
      exec ${pkgs.python312}/bin/python3 ${workflowScripts}/dotfiles_workflow.py "$@"
    '';

  sessionCommand = pkgs.writeShellScriptBin "dotfiles-session" ''
    export PATH="${workflowRuntimePath}:$PATH"
    export PYTHONPATH="${workflowScripts}"
    export DOTFILES_WORKFLOW_PROVIDER_CONFIGURATIONS=${lib.escapeShellArg (builtins.toJSON providerRunConfigurations)}
    exec ${pkgs.python312}/bin/python3 ${dotfilesWorkflowPack}/supervised-session/scripts/dotfiles_session.py "$@"
  '';

  workflowWaitCommand = pkgs.writeShellScriptBin "dotfiles-workflow-wait" ''
    export PATH="${workflowRuntimePath}:$PATH"
    exec ${pkgs.python312}/bin/python3 ${workflowScripts}/wait_for_dotfiles_workflow.py "$@"
  '';

  workflowAnswerCommand = pkgs.writeShellScriptBin "dotfiles-workflow-answer" ''
    export PATH="${workflowRuntimePath}:$PATH"
    exec ${pkgs.python312}/bin/python3 ${workflowScripts}/answer_dotfiles_workflow.py "$@"
  '';
  workflowCommands = [
    {
      commandName = "dotfiles-fix-loop";
      workflowName = "dotfiles-fix-loop";
      argumentNames = [
        "root"
        "task"
        "test_command"
        "commit_message"
        "lint_command"
        "upstream"
      ];
    }
    {
      commandName = "dotfiles-housekeeping";
      workflowName = "dotfiles-housekeeping";
      argumentNames = [
        "root"
        "subtree"
      ];
    }
    {
      commandName = "dotfiles-test-cut";
      workflowName = "dotfiles-test-cut";
      argumentNames = [
        "root"
        "subtree"
      ];
    }
    {
      commandName = "dotfiles-avatar-rust-analysis";
      workflowName = "avatar-rust-analysis";
      argumentNames = [
        "avatar_root"
        "standards_file"
        "output_directory"
      ];
    }
    {
      commandName = "dotfiles-compose-page";
      workflowName = "compose-page";
      argumentNames = [
        "brief"
        "output"
        "constraints"
      ];
    }
    {
      commandName = "dotfiles-research-pulse";
      workflowName = "research-pulse";
      argumentNames = [
        "topic"
        "accounts"
        "max_items"
      ];
    }
  ];

  catalogedCommands = workflowCommands ++ [
    {
      commandName = "dotfiles-session";
      workflowName = "supervised-session";
    }
  ];

  workflowCommandCatalogEntry = workflowCommand: ''
    yq --output-format=json --indent=0 \
      '{"command": "${workflowCommand.commandName}", "purpose": (.description | split(". ") | .[0] | sub("\.\s*$", ""))}' \
      ${dotfilesWorkflowPack}/${workflowCommand.workflowName}/${workflowCommand.workflowName}.yaml
  '';

  workflowCommandCatalog =
    pkgs.runCommand "dotfiles-workflow-commands.json"
      {
        nativeBuildInputs = [
          pkgs.yq-go
          pkgs.jq
        ];
      }
      ''
        {
        ${lib.concatMapStrings workflowCommandCatalogEntry catalogedCommands}
        } | jq --slurp . > "$out"
      '';

  workflowListCommand = pkgs.writeShellScriptBin "dotfiles-workflows" ''
    exec ${pkgs.jq}/bin/jq --raw-output '.[] | "\(.command)\t\(.purpose)"' ${workflowCommandCatalog}
  '';
in
{
  home.packages = [
    archon
    workflowWaitCommand
    workflowAnswerCommand
    workflowListCommand
    sessionCommand
  ]
  ++ map mkWorkflowCommand workflowCommands;

  home.file = {
    ".archon/config.yaml".source = archonConfiguration;
    ".archon/plugins".source = "${archon}/share/archon/plugins";
    ".archon/workflows/dotfiles".source = dotfilesWorkflowPack;
  };

  xdg.dataFile."dotfiles/workflow-commands.json".source = workflowCommandCatalog;
}

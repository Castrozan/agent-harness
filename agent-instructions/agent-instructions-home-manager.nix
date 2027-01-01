{
  config,
  hostname ? "",
  inputs,
  pkgs,
  ...
}:
let
  codingSkillInstall = import ./skills/development/coding/install {
    inherit pkgs;
  };

  uiSkillInstall = import ./skills/development/ui/install { inherit pkgs; };

  subagentPin =
    role: key:
    let
      definition = builtins.readFile (./rulesync/sources/subagents + "/${role}.md");
      pin = builtins.match ".*\n  ${key}: ([a-z0-9.-]+)\n.*" definition;
    in
    if pin == null then null else builtins.head pin;

  subagentJobs = {
    explore = "search and read";
    software-engineer = "implement a decided design";
  };
in
{
  imports = [
    ../plugin-distribution/home-manager.nix
    ./production-plugin/home-manager.nix
    ./wellput-plugin/user-configuration-home-manager.nix
    ../agent-to-agent-communication/client/a2a-client-home-manager.nix
    ../../tools/orchestrator/orchestrator-home-manager.nix
    ../servants/servants-home-manager.nix
    ../session-control/agent-session-control-home-manager.nix
    ../workflows/workflows-home-manager.nix
    ./dotfiles-checkout-agent-surfaces/dotfiles-repo-agent-instructions-home-manager.nix
    ./dotfiles-checkout-agent-surfaces/dotfiles-repo-skills-home-manager.nix
    ./skills/media/twitter/install/twitter-home-manager.nix
    ./skills/services/url-shortener/url-shortener-cli-home-manager.nix
    ../../tools/read-it-later/cli-home-manager.nix
    inputs.memory-system.homeManagerModules.default
    ./skills/knowledge/todo/install/todo-home-manager.nix
    ../model-sheet/model-sheet-home-manager.nix
  ];

  modelSheet.pinnedRoles = builtins.mapAttrs (role: job: {
    inherit job;
    tier = subagentPin role "model";
    reasoningEffort = subagentPin role "model_reasoning_effort";
  }) subagentJobs;

  programs = {
    orchestrator.userModelPath = "~/.dotfiles/private-configuration/agent-harness/user-model/USER.md";

    memory-system = {
      knowledgeFolder = "${config.home.homeDirectory}/.dotfiles";
      ignoredKnowledgeFiles = [
        "HEARTBEAT.md"
        "private-configuration/agent-harness/user-model/USER.md"
      ];
    };

    ril = {
      forgePythonPath = ./skills/development/forge/scripts;
      machineName = hostname;
      repositoryName = ".dotfiles";
    };
  };

  home.packages = codingSkillInstall.packages ++ uiSkillInstall.packages;
}

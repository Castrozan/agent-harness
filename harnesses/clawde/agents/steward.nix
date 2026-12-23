{
  pkgs,
  lib,
  hostname,
  config,
  ...
}:
let
  machinesRegistryPath = ../../../../private-configuration/machines.nix;
  machinesRegistry =
    if builtins.pathExists machinesRegistryPath then import machinesRegistryPath else { };

  localWrapperRepoPath = machinesRegistry.${hostname}.localWrapperRepoPath or null;

  localInstructions = import ./steward/instructions.nix {
    inherit lib hostname localWrapperRepoPath;
  };

  modelByHarness = {
    claude = "sonnet";
    codex = "gpt-6.1-terra";
    opencode = "opencode/ling-3.0-flash-fin-free";
  };
  reasoningEffort = "high";
in
{
  imports = [
    ./steward/validation-resource-bound.nix
    ./steward/cycle
    ../../../model-sheet/model-sheet-home-manager.nix
  ];

  modelSheet.pinnedRoles.steward = {
    job = "unattended upkeep";
    tier = modelByHarness.claude;
    inherit reasoningEffort;
    otherHarnessModels = removeAttrs modelByHarness [ "claude" ];
  };

  clawdeAgentSkillSets.steward = [
    "coding"
    "ci-watcher"
    "nix"
    "deep-work"
    "workspace"
    (if pkgs.stdenv.hostPlatform.isDarwin then "rex" else "herdr")
    "agent-session"
    "review"
  ];

  clawde.agents.steward = {
    type = "generic";
    harness = "claude";
    harnessFallbackChain = [
      "codex"
      "opencode"
    ];
    inherit modelByHarness reasoningEffort;
    permissionMode = "bypassPermissions";
    dailySessionRotation = true;
    skillDirectories = [ config.clawdeAgentSkillSetDirectories.steward ];
    denyToolPatterns = [
      "mcp__chrome-devtools__*"
      "mcp__browser-use__*"
      "mcp__codex__*"
      "mcp__a2a__*"
      "mcp__claude_ai_Gmail__*"
      "mcp__claude_ai_Google_Calendar__*"
      "mcp__claude_ai_Google_Drive__*"
      "mcp__plugin_discord_discord__*"
      "Skill(discord:configure)"
      "Skill(discord:access)"
    ];
    personality =
      localInstructions.identityDirective
      + localInstructions.machineLocalWrapperDirective
      + localInstructions.repoCiToolingDirective;
    mcpServers = { };
    expose.a2a.agentDescriptionForCard = "keeps every machine's checkout synced, green and pushed";
  };
}

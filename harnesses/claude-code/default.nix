{ ... }:
{
  imports = [
    ./launch/claude-binary-package.nix
    ./model-providers/chatgpt-subscription
    ./model-providers/context-pictures
    ./settings
    ../../../agent-harness/measurement-and-reporting/claude-telemetry/claude-telemetry-home-manager.nix
    ./launch/interactive-claude-command.nix
    ./launch/temporary-directory-retention-home-manager.nix
    ./skills/runtime-packages-home-manager.nix
    ../../../agent-harness/hooks/integrations/claude/claude-hooks-home-manager.nix
    ./mcps
    ./model-providers/opencode-go
    ./plugins/automatic-updates-home-manager.nix
    ./plugins/avatar-plugin-home-manager.nix
    ./plugins/declared-marketplace-sources-home-manager.nix
    ./plugins/production-plugin-home-manager.nix
    ./plugins/retired-marketplaces-home-manager.nix
    ./private.nix
    ./scripts
    ../../model-sheet/model-sheet-home-manager.nix
  ];

  modelSheet.tierModels.claude = {
    fable = "fable";
    opus = "opus";
    sonnet = "sonnet";
    haiku = "haiku";
  };
}

{
  pkgs,
  lib,
  config,
}:
let
  yamlFormat = pkgs.formats.yaml { };
in
{
  archonConfiguration = yamlFormat.generate "archon-config.yaml" {
    defaultAssistant = "claude";
    assistants =
      lib.optionalAttrs (config ? claude) {
        claude.claudeBinaryPath = "${config.claude.unwrappedPackage}/bin/claude";
      }
      // lib.optionalAttrs (config ? codex) {
        codex.codexBinaryPath = "${config.codex.unwrappedPackage}/bin/codex";
      };
  };

  providerRunConfigurations = lib.genAttrs [ "claude" "codex" ] (
    provider:
    yamlFormat.generate "archon-run-${provider}.yaml" (
      {
        assistant = provider;
        env.CLAUDE_CODE_WORKSPACE_STATE_FILE = "/dev/null";
      }
      // lib.optionalAttrs (provider == "codex") {
        tiers.large = {
          provider = "codex";
          model = "gpt-6.2-sol";
        };
      }
    )
  );
}

{
  pkgs,
  mkEvalCheck,
  helpers,
  self,
  ...
}:
let
  inherit (pkgs) lib;

  cfg = helpers.homeManagerTestConfigurationForEvaluatingSystem [
    self.homeManagerModules.claude-code
  ];

  userSettingsEnabledPlugins =
    (builtins.fromJSON cfg.home.file.".claude/settings.json.nix-source".source.baseSettings.text)
    .enabledPlugins;

  retirementActivation = cfg.home.activation.removeRetiredClaudeMarketplaces;

  hostMods = import ../. { inherit pkgs; };
  hostInteractiveSessionModsDirectory = hostMods.interactiveSessionModsDirectory;
in
{
  claude-user-settings-enable-no-interactive-mod =
    mkEvalCheck "claude-user-settings-enable-no-interactive-mod"
      (
        userSettingsEnabledPlugins == {
          "dotfiles@dotagents" = true;
          "avatar@avatar" = true;
        }
      )
      "user settings reach every Claude process, including clawde agents that launch the unwrapped binary, so they enable only the dotfiles plugin and the avatar plugin, which production-plugin-avatar-carries-only-skills holds to skills alone; the compaction brief travels inside the dotfiles plugin, and an interactive mod enabled there would send keep-warm pings, hold channel messages, or rewrite prompts in fleet sessions nobody is watching";

  claude-interactive-launcher-loads-the-mods-directory =
    let
      capturePluginDirectory = pkgs.writeShellScript "capture-claude-plugin-directory" ''
        while [ "$#" -gt 1 ]; do
          if [ "$1" = --plugin-dir ]; then
            printf '%s\n' "$2"
            exit 0
          fi
          shift
        done
        exit 1
      '';
    in
    pkgs.runCommand "claude-interactive-launcher-loads-the-mods-directory" { } ''
      sed 's|^CLAUDE_LAUNCHER_BINARY=.*|CLAUDE_LAUNCHER_BINARY=${capturePluginDirectory}|' \
        ${cfg.claude.package}/bin/claude > launcher
      export HOME="$PWD"
      test "$(${pkgs.bash}/bin/bash launcher)" = "${cfg.claude.interactiveSessionModsDirectory}"
      for organization in claude_team claude_enterprise; do
        printf '{"oauthAccount":{"organizationType":"%s"}}' "$organization" > .claude.json
        test "$(${pkgs.bash}/bin/bash launcher)" = "${hostMods.managedSessionModsDirectory}"
      done
      mkdir personal
      echo '{"oauthAccount":{"organizationType":"claude_max"}}' > personal/.claude.json
      test "$(CLAUDE_CONFIG_DIR="$PWD/personal" ${pkgs.bash}/bin/bash launcher)" = "${cfg.claude.interactiveSessionModsDirectory}"
      touch "$out"
    '';

  claude-cache-tax-writes-no-transcript-messages =
    pkgs.runCommandLocal "claude-cache-tax-writes-no-transcript-messages" { }
      ''
        ! grep -n '$.ui.log(' ${hostInteractiveSessionModsDirectory}/cache-tax/hooks/register.ts
        touch "$out"
      '';

  claude-crayon-leaves-first-fullscreen-draw-to-engine =
    pkgs.runCommandLocal "claude-crayon-leaves-first-fullscreen-draw-to-engine" { }
      ''
        grep -n 'props: { onScreen: \[null, { of: ' ${hostInteractiveSessionModsDirectory}/crayon/hooks/register.tsx
        touch "$out"
      '';

  claude-context-pictures-service-renders-old-context =
    let
      requestBody = pkgs.writeText "old-context-request.json" (
        builtins.toJSON {
          model = "claude-opus-5-6";
          max_tokens = 16;
          system = [
            {
              type = "text";
              text = lib.concatStrings (
                lib.replicate 400 "The harness wrote src/module/file.ts and reported exit code 0. "
              );
            }
          ];
          messages = [
            {
              role = "user";
              content = "hi";
            }
            {
              role = "system";
              content = [
                {
                  type = "tool_addition";
                  tool = {
                    type = "tool_definition";
                    definition = {
                      name = "announced_tool";
                      description = "A tool announced in an old turn.";
                      input_schema.type = "object";
                    };
                  };
                }
              ];
            }
          ]
          ++ lib.concatLists (
            lib.replicate 30 [
              {
                role = "assistant";
                content = lib.concatStrings (lib.replicate 40 "The checks passed and nothing else changed. ");
              }
              {
                role = "user";
                content = lib.concatStrings (lib.replicate 40 "Run the checks again and report the result. ");
              }
            ]
          );
        }
      );
    in
    pkgs.runCommandLocal "claude-context-pictures-service-renders-old-context"
      {
        nativeBuildInputs = [
          pkgs.curl
          pkgs.jq
        ];
        __darwinAllowLocalNetworking = true;
      }
      ''
        service=$(sed -n "s/^const PICTURE_SERVICE_COMMAND = '\(.*\)'$/\1/p" \
          ${hostInteractiveSessionModsDirectory}/context-pictures/hooks/register.ts)
        curl --fail --silent --unix-socket "$("$service" start)" --data-binary @${requestBody} \
          http://context-pictures/ > answer.json
        jq --exit-status '[.. | objects | select(.type? == "image")] | length > 0' answer.json
        jq --exit-status '.messages | length < 62' answer.json
        jq --exit-status '[.messages[].content | arrays[] | select(.type == "tool_addition").tool.definition.name] == ["announced_tool"]' answer.json
        touch "$out"
      '';

  claude-interactive-settings-enable-no-plugin =
    mkEvalCheck "claude-interactive-settings-enable-no-plugin"
      (
        !(cfg.claude.interactiveSessionSettings ? enabledPlugins)
        && cfg.claude.interactiveSessionSettings.pluginConfigs ? "airquote@inline"
      )
      "mods loaded with --plugin-dir read their options under the inline plugin key and need no enablement";

  claude-retired-marketplaces-go-before-settings-seeding =
    mkEvalCheck "claude-retired-marketplaces-go-before-settings-seeding"
      (builtins.elem "seedClaudeSettingsAsMutableFile" retirementActivation.before)
      "removing a marketplace rewrites settings.json, so only the seeding that runs afterwards leaves it matching the nix source";
}

{
  helpers,
  pkgs,
  lib,
  self,
  ...
}:
let
  inherit (helpers) mkEvalCheck;
  cfg = helpers.homeManagerTestConfigurationForEvaluatingSystem [
    self.homeManagerModules.grok-build
  ];
  packageNames = map (package: package.name or package.pname or "") cfg.home.packages;
  canonicalSubagentFileNames = builtins.attrNames (
    lib.filterAttrs (fileName: fileType: fileType == "regular" && lib.hasSuffix ".md" fileName) (
      builtins.readDir ../../../agent-instructions/rulesync/sources/subagents
    )
  );
in
{
  grok-build-package-installed = mkEvalCheck "grok-build-package-installed" (builtins.any (
    name: lib.hasPrefix "grok-build" name
  ) packageNames) "grok-build module must install the grok-build package";

  grok-build-global-instructions = mkEvalCheck "grok-build-global-instructions" (
    builtins.hasAttr ".grok/AGENTS.md" cfg.home.file
    &&
      toString cfg.home.file.".grok/AGENTS.md".source
      == "${cfg.agentPlugins.bundle}/plugin/instructions/core.md"
  ) "grok-build must deploy canonical core instructions to ~/.grok/AGENTS.md";

  grok-build-config-is-mutable = mkEvalCheck "grok-build-config-is-mutable" (
    !(builtins.hasAttr ".grok/config.toml" cfg.home.file)
    && builtins.hasAttr ".grok/config.toml.nix-source" cfg.home.file
    && builtins.elem "linkGeneration" cfg.home.activation.seedGrokConfigAsMutableFile.after
  ) "grok-build must seed ~/.grok/config.toml as a mutable file from .grok/config.toml.nix-source";

  grok-build-config-nix-source-valid =
    pkgs.runCommand "check-grok-build-config-nix-source-valid"
      { nativeBuildInputs = [ pkgs.python312 ]; }
      ''
        python3 - ${cfg.home.file.".grok/config.toml.nix-source".source} <<'PY'
        from pathlib import Path
        import sys
        import tomllib

        config = tomllib.loads(Path(sys.argv[1]).read_text())
        assert config["cli"]["auto_update"] is False
        assert config["features"]["telemetry"] is False
        assert config["subagents"]["enabled"] is True
        assert config["compat"]["claude"]["rules"] is False
        assert config["compat"]["claude"]["hooks"] is False
        assert config["compat"]["claude"]["agents"] is False

        skill_paths = config["skills"]["paths"]
        assert any(path.endswith("/dotfiles/plugin/skills") for path in skill_paths)
        assert any(path.endswith("/avatar/skills") for path in skill_paths)

        expected_events = {
            "SessionStart",
            "UserPromptSubmit",
            "PreToolUse",
            "PostToolUse",
            "Stop",
            "SubagentStop",
        }
        assert set(config["hooks"]) == expected_events
        for event, groups in config["hooks"].items():
            assert groups, f"missing hook group for {event}"
            for group in groups:
                for hook in group["hooks"]:
                    assert "--surface=grok" in hook["command"]
        PY
        touch "$out"
      '';

  grok-build-canonical-subagents = mkEvalCheck "grok-build-canonical-subagents" (builtins.all
    (
      fileName:
      builtins.hasAttr ".grok/agents/${fileName}" cfg.home.file
      &&
        toString cfg.home.file.".grok/agents/${fileName}".source
        == "${cfg.agentPlugins.bundle}/plugin/agents/${fileName}"
    )
    canonicalSubagentFileNames
  ) "grok-build must deploy every canonical subagent definition into ~/.grok/agents/";
}

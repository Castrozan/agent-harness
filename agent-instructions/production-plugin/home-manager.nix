{
  pkgs,
  lib,
  hostname,
  inputs,
  isDarwin,
  config,
  latest,
  ...
}:
let
  distribution = import ../../plugin-distribution { inherit pkgs; };
  desktopComputerUse = import ../skills/workstation/desktop/install { inherit pkgs inputs; };
  source = import ./. {
    inherit
      pkgs
      inputs
      lib
      hostname
      isDarwin
      ;
    inherit (config.home) homeDirectory;
    chromePackage = latest.google-chrome;
    componentSkillSourceDirectoryByName = import ../interactive-skill-catalog/component-skills.nix {
      inherit inputs;
    };
  };
  generatedBundle = distribution.buildPlugin {
    inherit source;
    inherit (config.agentPlugins) opencodeDataRoot;
  };
  checkoutLinks = pkgs.writeText "agent-plugin-checkout-links.json" (
    builtins.toJSON {
      skills = config.agentPlugins.checkoutSkillPaths;
      skillCategories = lib.mapAttrs (name: _: pkgs.liveCheckoutPath (../skills + "/${name}")) (
        lib.filterAttrs (_: type: type == "directory") (builtins.readDir ../skills)
      );
      sharedInstructions = {
        "core-rules" = pkgs.liveCheckoutPath ../core-rules;
        "interactive-communication.md" = pkgs.liveCheckoutPath ../interactive-communication.md;
      };
    }
  );
  checkoutLinkedBundle = pkgs.runCommandLocal "agent-plugin-bundle" { } ''
    cp -a ${generatedBundle} "$out"
    chmod -R u+w "$out"
    ${pkgs.python312}/bin/python3 ${./scripts/link_checkout_skills.py} ${checkoutLinks} "$out"
  '';
in
{
  options.agentPlugins = {
    opencodeDataRoot = lib.mkOption {
      type = lib.types.str;
      default = "${config.xdg.stateHome}/agent-plugins/opencode";
      readOnly = true;
      description = "Deployment-owned persistent state for native OpenCode plugin processes.";
    };
    checkoutSkillPaths = lib.mkOption {
      type = lib.types.attrsOf lib.types.str;
      default = lib.mapAttrs (_: pkgs.liveCheckoutPath) source.checkoutSkills;
      readOnly = true;
      description = "Checkout directory of each repository skill, keyed by its path inside the plugin.";
    };
    bundle = lib.mkOption {
      type = lib.types.package;
      default = checkoutLinkedBundle;
      readOnly = true;
      description = "Complete production plugin and native discovery projections.";
    };
  };

  config.home = {
    inherit (desktopComputerUse) packages;
    file.".local/share/agent-plugins/dotfiles".source = config.agentPlugins.bundle;

  };
}

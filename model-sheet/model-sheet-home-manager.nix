{
  config,
  lib,
  pkgs,
  ...
}:
let
  inherit (lib) mkOption types;

  tierNames = [
    "fable"
    "opus"
    "sonnet"
    "haiku"
  ];

  tierModelsType = types.submodule {
    options = lib.genAttrs tierNames (_: mkOption { type = types.str; });
  };

  pinnedRoleType = types.submodule {
    options = {
      job = mkOption { type = types.str; };
      tier = mkOption { type = types.nullOr types.str; };
      reasoningEffort = mkOption {
        type = types.nullOr types.str;
        default = null;
      };
      otherHarnessModels = mkOption {
        type = types.attrsOf types.str;
        default = { };
      };
    };
  };

  localModelType = types.submodule {
    options.contextWindow = mkOption { type = types.ints.positive; };
  };

  lineup = pkgs.writeText "model-sheet-lineup.json" (
    builtins.toJSON {
      inherit tierNames;
      inherit (config.modelSheet) tierModels pinnedRoles localModels;
    }
  );

  modelSheet = pkgs.writeShellScriptBin "model-sheet" ''
    export PYTHONPATH=${pkgs.liveCheckoutPath ./scripts}
    export PATH=${pkgs.librsvg}/bin:$PATH
    exec ${pkgs.python312}/bin/python3 -P ${pkgs.liveCheckoutPath ./scripts}/model_sheet.py ${lineup} "$@"
  '';
in
{
  options.modelSheet = {
    tierModels = mkOption {
      type = types.attrsOf tierModelsType;
      default = { };
    };
    pinnedRoles = mkOption {
      type = types.attrsOf pinnedRoleType;
      default = { };
    };
    localModels = mkOption {
      type = types.attrsOf localModelType;
      default = { };
    };
  };

  config = {
    modelSheet.pinnedRoles.owning-session = {
      job = "requirements, architecture, judgment";
      tier = lib.head tierNames;
      reasoningEffort = "high";
    };

    home.packages = [ modelSheet ];
  };
}

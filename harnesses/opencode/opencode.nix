{
  pkgs,
  lib,
  config,
  ...
}:
let
  opencodeGo = import ./go-provider.nix { inherit (config.home) homeDirectory; };
  opencode-unwrapped = import ./upstream-package.nix { inherit pkgs; };

  interactiveInstructions = import ./instructions/interactive-instructions.nix {
    inherit pkgs lib;
    inherit (config.home) homeDirectory;
  };

  interactiveSessionConfigOverlay =
    pkgs.writeText "opencode-interactive-session-config-overlay.json"
      (
        builtins.toJSON {
          instructions = [ interactiveInstructions.joinedPath ];
        }
      );

  opencode-authenticated = pkgs.writeShellScriptBin "opencode" ''
    export OPENCODE_LAUNCHER_API_KEY_FILE=${lib.escapeShellArg opencodeGo.apiKeyFile}
    export OPENCODE_LAUNCHER_BINARY=${opencode-unwrapped}/bin/opencode
    exec ${pkgs.bash}/bin/bash ${pkgs.liveCheckoutPath ./scripts/launch_authenticated_opencode.sh} "$@"
  '';

  opencode = pkgs.writeShellScriptBin "opencode" ''
    export OPENCODE_LAUNCHER_AUTHENTICATED=${opencode-authenticated}/bin/opencode
    export OPENCODE_LAUNCHER_CONFIG_OVERLAY=${interactiveSessionConfigOverlay}
    export OPENCODE_LAUNCHER_INSTRUCTIONS_FILE=${lib.escapeShellArg interactiveInstructions.joinedPath}
    export OPENCODE_LAUNCHER_INSTRUCTIONS_REFRESH=${interactiveInstructions.refresh}
    exec ${pkgs.bash}/bin/bash ${pkgs.liveCheckoutPath ./scripts/launch_opencode.sh} "$@"
  '';

in
{
  options.opencode.unwrappedPackage = lib.mkOption {
    type = lib.types.package;
    default = opencode-authenticated;
    readOnly = true;
    description = "opencode without the interactive wrapper that overlays the human's own reply-shape instructions through OPENCODE_CONFIG, but still exporting OPENCODE_API_KEY from the agenix secret. An autonomous harness sets its own per-agent OPENCODE_CONFIG and must launch this, because the wrapper's overlay would replace it, while a paid opencode-go model still needs the key the plain upstream binary would never read.";
  };

  config.home = {
    packages = [ opencode ];
    activation.joinOpencodeInteractiveInstructions = lib.hm.dag.entryAfter [
      "linkGeneration"
    ] "run ${interactiveInstructions.refresh}";
    file.".local/bin/opencode".source = "${opencode}/bin/opencode";
  };
}

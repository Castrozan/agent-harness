{
  pkgs,
  lib,
  config,
  ...
}:
let
  fetchPrebuiltBinary = import ../../../repository/nix-library/fetch-prebuilt-binary.nix {
    inherit pkgs;
  };

  version = "1.7.0";

  piUpstreamReleaseDescriptorBySystem = {
    "x86_64-linux" = {
      releaseAssetName = "pi-linux-x64.tar.gz";
      sha256 = "sha256-QvftZ+g/cn/lHdJ0bVDcRcfReEFZqVGClqKCQCrGj0o=";
      buildInputs = [ pkgs.xorg.libxcb ];
    };
    "aarch64-darwin" = {
      releaseAssetName = "pi-darwin-arm64.tar.gz";
      sha256 = "sha256-/5WprhYKVbsEF7NQMahsP6UrOSFpmfulQLU1aPLvxus=";
      buildInputs = [ ];
    };
  };

  currentHostSystem = piUpstreamReleaseDescriptorBySystem.${pkgs.stdenv.hostPlatform.system};

  pi-unwrapped = fetchPrebuiltBinary {
    pname = "pi-coding-agent";
    inherit version;
    url = "https://github.com/earendil-works/pi/releases/download/v${version}/${currentHostSystem.releaseAssetName}";
    inherit (currentHostSystem) sha256 buildInputs;
    binaryName = "pi";
    archivePrefixToInstall = "pi";
  };

  searchToolsThePiFileToolsShellOutTo = lib.makeBinPath [
    pkgs.ripgrep
    pkgs.fd
  ];

  interactiveInstructions = import ./interactive-instructions.nix {
    inherit pkgs lib;
    inherit (config.home) homeDirectory;
  };
  interactiveGuardPath = ".pi/dotfiles/human-facing-reply-guard.js";

  pi = pkgs.writeShellScriptBin "pi" ''
    export PATH="${searchToolsThePiFileToolsShellOutTo}:$PATH"
    export PI_SKIP_VERSION_CHECK="''${PI_SKIP_VERSION_CHECK:-1}"
    export PI_TELEMETRY="''${PI_TELEMETRY:-0}"
    export PI_UNWRAPPED_BINARY="${pi-unwrapped}/pi"
    export PI_INTERACTIVE_REPLY_RULES_FILE=${lib.escapeShellArg interactiveInstructions.joinedPath}
    export PI_INTERACTIVE_REPLY_RULES_REFRESH=${interactiveInstructions.refresh}
    export PI_HUMAN_REPLY_GUARD_EXTENSION=${lib.escapeShellArg "${config.home.homeDirectory}/${interactiveGuardPath}"}
    exec ${pkgs.bash}/bin/bash ${pkgs.liveCheckoutPath ./scripts/launch-pi-with-the-interactive-reply-rules.sh} "$@"
  '';
in
{
  options.pi.package = lib.mkOption {
    type = lib.types.package;
    default = pi;
    readOnly = true;
    description = "The pi coding agent package used across all pi modules. Its upstream release is a directory of sidecar assets around a Bun single-file executable rather than one relocatable binary, so the store path holds the unpacked release and this wrapper is what puts a `pi` on PATH.";
  };

  config.home = {
    packages = [ pi ];
    activation.joinPiInteractiveInstructions = lib.hm.dag.entryAfter [
      "linkGeneration"
    ] "run ${interactiveInstructions.refresh}";
    file = {
      ".local/bin/pi".source = "${pi}/bin/pi";
      ${interactiveGuardPath}.source =
        "${config.agentPlugins.bundle}/plugin/native/pi/human-facing-reply-guard.js";
    };
  };
}

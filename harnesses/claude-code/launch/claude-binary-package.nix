{
  pkgs,
  lib,
  hostname,
  ...
}:
let
  fetchPrebuiltBinary = import ../../../../repository/nix-library/fetch-prebuilt-binary.nix {
    inherit pkgs;
  };

  version = "2.1.353";
  bucket = "https://storage.googleapis.com/claude-code-dist-86c565f3-f756-42ad-8dfa-d59b1c096819/claude-code-releases";

  platformBinaryHashBySystem = {
    "x86_64-linux" = {
      platform = "linux-x64";
      sha256 = "sha256-bIu/QfaTYuhKtiv8JhzW0ZHejIwAT+TEqTd05MCN85k=";
    };
    "aarch64-darwin" = {
      platform = "darwin-arm64";
      sha256 = "sha256-xLWWXdvFoEjwMOSk/8ev5XLIXeET7K8m8e0dvisSXeU=";
    };
  };

  currentSystem = platformBinaryHashBySystem.${pkgs.stdenv.hostPlatform.system};

  claude-code-unwrapped = fetchPrebuiltBinary {
    pname = "claude-code-unwrapped";
    binaryName = "claude";
    inherit version;
    inherit (currentSystem) sha256;
    url = "${bucket}/${version}/${currentSystem.platform}/claude";
  };

  claudeEnvironmentVariables = import ../settings/environment-variables.nix { inherit pkgs; };

  exportLinesForClaudeEnvironment = lib.concatStringsSep "\n" (
    lib.mapAttrsToList (name: value: ''export ${name}="${value}"'') claudeEnvironmentVariables
  );

  folderScopeEnvironment = import ../../folder-scoped-tools/environment.nix {
    inherit pkgs lib hostname;
  };

  keepPluginsInTheirFolders = lib.optionalString (folderScopeEnvironment != { }) ''
    ${lib.toShellVars folderScopeEnvironment}
    source ${pkgs.liveCheckoutPath ../scripts/keep-plugins-in-their-folders.sh}
  '';

  pluginDirectoriesOfEverySession =
    lib.concatMapStringsSep " " (mod: "--plugin-dir ${pkgs.liveCheckoutPath mod}")
      [
        ../plugins/mods/compaction-brief
        ../plugins/mods/rarely-used-tools
        ../plugins/mods/show-what-prompts-name
      ];

  claude-code = pkgs.writeShellScriptBin "claude" ''
    ${exportLinesForClaudeEnvironment}
    if [ -z "''${ANTHROPIC_BASE_URL:-}" ]; then
      export CLAUDE_STREAM_FIRST_BYTE_TIMEOUT_MS=30000
    fi
    if { [ -n "''${HERDR_PANE_ID:-}" ] || [ "''${TERM_PROGRAM:-}" = "rex" ]; } && [ -z "''${CLAUDE_CODE_FORCE_TERMINAL_IMAGES:-}" ]; then
      export CLAUDE_CODE_FORCE_TERMINAL_IMAGES=1
    fi
    if [ "''${TERM_PROGRAM:-}" = "WezTerm" ] && [ -z "''${FORCE_HYPERLINK+set}" ]; then
      export FORCE_HYPERLINK=1
    fi
    ${pkgs.bash}/bin/bash ${pkgs.liveCheckoutPath ../scripts/pre-approve-current-workspace-trust-dialog.sh} "${pkgs.jq}/bin/jq" || true
    case "''${1:--}" in
      -*)
        ${keepPluginsInTheirFolders}
        set -- ${pluginDirectoriesOfEverySession} "$@"
        ;;
    esac
    exec ${claude-code-unwrapped}/bin/claude "$@"
  '';
in
{
  options.claude.unwrappedPackage = lib.mkOption {
    type = lib.types.package;
    default = claude-code;
    readOnly = true;
    description = "Claude Code with the shared environment and workspace trust setup. Autonomous agents use this package because the interactive reply rules apply while a human drives the keyboard.";
  };
}

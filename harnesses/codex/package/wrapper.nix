{
  pkgs,
  lib,
  config,
  hostname ? "",
  ...
}:
let
  folderScopeEnvironment = import ../../folder-scoped-tools/environment.nix {
    inherit pkgs lib hostname;
  };
  codex-unwrapped = import ./unwrapped.nix { inherit pkgs; };

  interactiveInstructions = import ../interactive-instructions.nix {
    inherit pkgs lib;
    inherit (config.home) homeDirectory;
  };

  profilePython = pkgs.python312.withPackages (pythonPackages: [ pythonPackages.tomli-w ]);

  profileSeed = pkgs.writeShellScript "seed-codex-interactive-profile" ''
    ${interactiveInstructions.refresh}
    profile="$HOME/.codex/dotfiles-interactive.config.toml"
    if [ "$profile.seeded" -nt ${interactiveInstructions.joinedPath} ]; then
      exit 0
    fi
    ${profilePython}/bin/python3 ${pkgs.liveCheckoutPath ../config/seed_interactive_profile.py} \
      "$profile" ${interactiveInstructions.joinedPath} \
      && ${pkgs.coreutils}/bin/touch "$profile.seeded"
  '';

  hookTrustExecutable = pkgs.writeShellScript "codex-approve-discovered-hooks" ''
    exec ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ../scripts/hook_trust}/approve.py "$@"
  '';

  sessionPython = pkgs.python312.withPackages (pythonPackages: [
    pythonPackages.tomlkit
    pythonPackages.websockets
  ]);

  sessionExecutable = pkgs.writeShellScript "codex-private-session" ''
    exec ${sessionPython}/bin/python3 ${pkgs.liveCheckoutPath ../scripts/session_server}/launch_private_session.py "$@"
  '';

  codex = pkgs.writeShellApplication {
    name = "codex";
    bashOptions = [ ];
    runtimeEnv = {
      NPM_CONFIG_PREFIX = "/nonexistent";
      CODEX_LAUNCHER_DEVELOPER_INSTRUCTIONS_FILE = interactiveInstructions.joinedPath;
      CODEX_LAUNCHER_PROFILE_SEED_EXECUTABLE = "${profileSeed}";
      CODEX_LAUNCHER_CONFIG_SEED_EXECUTABLE = "${config.codex.configSeedExecutable}";
      CODEX_LAUNCHER_BINARY = "${codex-unwrapped}/bin/codex";
      CODEX_LAUNCHER_HOOK_TRUST_EXECUTABLE = "${hookTrustExecutable}";
      CODEX_LAUNCHER_SESSION_EXECUTABLE = "${sessionExecutable}";
      CODEX_LAUNCHER_REX_RESUME_EXECUTABLE = "/etc/codex/rex-resume";
    }
    // folderScopeEnvironment;
    text = ''exec ${pkgs.bash}/bin/bash ${pkgs.liveCheckoutPath ../scripts/codex} "$@"'';
  };
in
{
  options.codex.unwrappedPackage = lib.mkOption {
    type = lib.types.package;
    default = codex-unwrapped;
    readOnly = true;
    description = "The bare upstream codex binary, without the interactive wrapper that selects the human's instruction profile and injects sandbox mode and approval policy. An autonomous harness builds its own full argv and must launch this, because re-passing a flag the wrapper already injected makes codex exit 2.";
  };

  config.home = {
    packages = [ codex ];
    activation.seedCodexProfilesAsMutableFiles = lib.hm.dag.entryAfter [
      "linkGeneration"
    ] "run ${profileSeed}";
    file = {
      ".local/bin/codex".source = "${codex}/bin/codex";
    };
  };
}

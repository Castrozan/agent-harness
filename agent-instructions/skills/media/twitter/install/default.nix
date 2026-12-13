{
  pkgs,
  homeDir,
}:
let
  python = pkgs.python312;
  twikitVersion = "2.5.0";
  twikitVirtualenvPath = "${homeDir}/.local/share/twifork-venv";
  secretsDirectory = "${homeDir}/.secrets";
  twikitCookiesPath = "${homeDir}/.config/twikit/cookies.json";

  twitterScriptsDirectory = ../scripts;

  twikitCli = pkgs.writeShellScriptBin "twikit-cli" ''
    export PATH="${pkgs.lib.makeBinPath [ python ]}:$PATH"
    export TWIKIT_VERSION="${twikitVersion}"
    export TWIKIT_VIRTUALENV_PATH="${twikitVirtualenvPath}"
    export TWIKIT_COOKIES_PATH="${twikitCookiesPath}"
    export TWIKIT_SECRETS_DIRECTORY="${secretsDirectory}"
    export TWIKIT_SCRIPTS_DIRECTORY="${twitterScriptsDirectory}"
    export TWIKIT_FFMPEG_BINARY="${pkgs.ffmpeg}/bin/ffmpeg"
    export TWIKIT_WHISPER_BINARY="${pkgs.whisper-cpp}/bin/whisper-cli"
    exec ${pkgs.bash}/bin/bash "${twitterScriptsDirectory}/twikit-cli-entrypoint.sh" "$@"
  '';

  grokBuild = pkgs.callPackage ../../../../../harnesses/grok-build/package.nix { };

  grokSearch = pkgs.writeShellScriptBin "grok-search" ''
    export GROK_SEARCH_BINARY="${grokBuild}/bin/grok"
    exec ${python}/bin/python3 "${twitterScriptsDirectory}/grok_search.py" "$@"
  '';

  xDigest = pkgs.writeShellScriptBin "x-digest" ''
    export GROK_SEARCH_BINARY="${grokBuild}/bin/grok"
    exec ${python}/bin/python3 "${twitterScriptsDirectory}/x_digest.py" "$@"
  '';
in
{
  inherit twikitCli xDigest;

  packages = [
    twikitCli
    grokSearch
    xDigest
  ];
}

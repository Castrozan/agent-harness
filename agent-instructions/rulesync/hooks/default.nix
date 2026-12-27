{
  pkgs,
  lib,
  hostname,
  isDarwin ? false,
  privateConfigRoot ? ../../../../private-configuration,
}:
let
  rulesync = import ../package.nix { inherit pkgs; };
  hookScripts = import ../../../hooks/flat-hook-scripts-directory.nix { inherit pkgs lib; };
  canonical = import ./source.nix {
    inherit
      lib
      hostname
      isDarwin
      privateConfigRoot
      ;
  };
  source = pkgs.writeText "rulesync-hooks.json" (builtins.toJSON canonical);
  builder = pkgs.replaceVars ./build_hooks.py {
    rulesyncExecutable = "${rulesync}/bin/rulesync";
    runner = null;
    surface = null;
  };
  runner = "${hookScripts}/run-hook";
  opencodeRunner = "${runner} dispatch";
in
pkgs.runCommand "rulesync-native-hooks"
  {
    nativeBuildInputs = [ pkgs.python312 ];
    passthru = { inherit source canonical builder; };
  }
  ''
    python3 ${builder} ${source} "$out" \
      --runner ${lib.escapeShellArg runner} \
      --opencode-runner ${lib.escapeShellArg opencodeRunner}
  ''

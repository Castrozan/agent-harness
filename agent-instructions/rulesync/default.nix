{ pkgs }:
let
  rulesync = import ./package.nix { inherit pkgs; };
  sources = pkgs.runCommand "rulesync-configuration-sources" { } ''
    mkdir -p "$out"
    cp -r ${./sources/subagents} "$out/subagents"
  '';

in
pkgs.runCommand "rulesync-agent-configuration"
  {
    nativeBuildInputs = [ pkgs.python312 ];
    passthru = { inherit sources; };
  }
  ''
    python3 ${./scripts/build_configuration.py} ${sources} "$out" \
      --rulesync ${rulesync}/bin/rulesync
  ''

{ pkgs, lib }:
let
  version = "1.0.112";

  platformPackageBySystem = {
    "x86_64-linux" = {
      name = "grok-linux-x64";
      hash = "sha256-FjTuZyXl6FRYxT8MGlRpLBb3ovYJIO3Vs3PQwcUseIE=";
    };
    "aarch64-darwin" = {
      name = "grok-darwin-arm64";
      hash = "sha256-Gpo35Cyxvd318b6pSYaXbB8lj0tlJ8bJ8xGZcSm5pv0=";
    };
  };

  platformPackage = platformPackageBySystem.${pkgs.stdenv.hostPlatform.system};
in
pkgs.stdenv.mkDerivation {
  pname = "grok-build";
  inherit version;

  src = pkgs.fetchurl {
    url = "https://registry.npmjs.org/@xai-official/${platformPackage.name}/-/${platformPackage.name}-${version}.tgz";
    inherit (platformPackage) hash;
  };

  nativeBuildInputs = [ pkgs.brotli ];
  sourceRoot = "package";
  dontStrip = true;
  dontFixup = true;

  installPhase = ''
    runHook preInstall
    mkdir -p $out/bin
    brotli --decompress bin/grok.br --output=$out/bin/grok
    chmod +x $out/bin/grok
    runHook postInstall
  '';

  meta = {
    description = "Grok Build terminal coding agent";
    homepage = "https://x.ai/cli";
    license = lib.licenses.unfree;
    platforms = builtins.attrNames platformPackageBySystem;
    mainProgram = "grok";
  };
}

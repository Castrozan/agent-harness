{ pkgs }:
let
  fetchPrebuiltBinary = import ../../../../repository/nix-library/fetch-prebuilt-binary.nix {
    inherit pkgs;
  };

  version = "0.180.0";

  codexUpstreamReleaseDescriptorBySystem = {
    "x86_64-linux" = {
      releaseTargetTriple = "x86_64-unknown-linux-musl";
      sha256 = "2cb8bcc392ab7d5a18e767bbd7350fbd88d499ada25d6ba7baaf33dc10b70cb2";
      buildInputs = with pkgs; [
        openssl
        libcap
        zlib
        ncurses
      ];
    };
    "aarch64-darwin" = {
      releaseTargetTriple = "aarch64-apple-darwin";
      sha256 = "5f97f7d00c22de7823bfd2da5561a0f76c444749b7b0917fd6ffaa33831934b1";
      buildInputs = [ ];
    };
  };

  currentHostSystem = codexUpstreamReleaseDescriptorBySystem.${pkgs.stdenv.hostPlatform.system};

  codexReleaseAssetUrl =
    assetName:
    "https://github.com/openai/codex/releases/download/rust-v${version}/${assetName}-${currentHostSystem.releaseTargetTriple}.tar.gz";
in
fetchPrebuiltBinary {
  pname = "codex";
  inherit version;
  url = codexReleaseAssetUrl "codex-package";
  inherit (currentHostSystem) sha256 buildInputs;
  archivePrefixToInstall = ".";
  preserveCodeSignature = pkgs.stdenv.hostPlatform.isDarwin;
  meta.mainProgram = "codex";
}

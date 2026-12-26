{ pkgs }:
let
  fetchPrebuiltBinary = import ../../../../../../repository/nix-library/fetch-prebuilt-binary.nix {
    inherit pkgs;
  };
  version = "0.1.0";
in
fetchPrebuiltBinary {
  pname = "desktop-computer-use";
  inherit version;
  url = "https://github.com/robzilla1738/blood-computer-use/releases/download/v${version}/computer-use-macos-arm64.tar.gz";
  sha256 = "sha256:28dc4f2e97b645970d24f3494b4223f2e7e2e28c1a402145decbc079f9d64e09";
  archiveBinaryPath = "computer-use-macos-arm64/computer-use";
  preserveCodeSignature = true;
  meta = {
    description = "Background macOS desktop control over MCP, written in Blood";
    homepage = "https://github.com/robzilla1738/blood-computer-use";
    license = pkgs.lib.licenses.mit;
    platforms = [ "aarch64-darwin" ];
    mainProgram = "desktop-computer-use";
  };
}

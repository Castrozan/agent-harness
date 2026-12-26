{ pkgs }:
let
  fetchPrebuiltBinary = import ../../../../../../repository/nix-library/fetch-prebuilt-binary.nix {
    inherit pkgs;
  };
  version = "0.3.0";
in
fetchPrebuiltBinary {
  pname = "clot";
  inherit version;
  url = "https://github.com/isthisben/clot/releases/download/v${version}/clot-macos-arm64.tar.gz";
  sha256 = "sha256:eef6b274041d36719744e8f174eb98cec99358eb24a9a966a0b3873637ae23ef";
  preserveCodeSignature = true;
  meta = {
    description = "Mac window recorder with click zooms";
    homepage = "https://github.com/isthisben/clot";
    license = pkgs.lib.licenses.mit;
    platforms = [ "aarch64-darwin" ];
    mainProgram = "clot";
  };
}

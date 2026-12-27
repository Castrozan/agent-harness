{ pkgs, inputs }:
let
  version = "0.1.0";
in
inputs.blood-nix.lib.${pkgs.stdenv.hostPlatform.system}.buildBloodPackage {
  pname = "desktop-computer-use";
  inherit version;
  src = pkgs.fetchFromGitHub {
    owner = "robzilla1738";
    repo = "blood-computer-use";
    rev = "v${version}";
    hash = "sha256-33Whe5cqaIXzi0QNZd87m/1Nhf+ByzrfXz4UAU+G0w4=";
  };
  patches = [ ./computer-use-announces-clicks.patch ];
  depsHash = "sha256-rWDZ4Mas7kmb601a4L7Rg3F/Y+VGNquyQlI7xqcXBD4=";
  entry = "computer.cli.main";
  binName = "desktop-computer-use";
  toolchain = "0.0.19";
  allowOldToolchain = true;
  meta = {
    description = "Background macOS desktop control over MCP, written in Blood";
    homepage = "https://github.com/robzilla1738/blood-computer-use";
    license = pkgs.lib.licenses.mit;
    platforms = [ "aarch64-darwin" ];
    mainProgram = "desktop-computer-use";
  };
}

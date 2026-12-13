{
  pkgs,
  config,
  ...
}:
let
  twitterCli = import ./default.nix {
    inherit pkgs;
    homeDir = config.home.homeDirectory;
  };
in
{
  home.packages = twitterCli.packages;
}

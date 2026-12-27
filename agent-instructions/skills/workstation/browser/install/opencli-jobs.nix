{
  pkgs,
  nodejs,
  muteAudio ? false,
}:
import ../../../../../../tools/opencli-jobs/opencli-jobs.nix {
  inherit pkgs nodejs muteAudio;
  browser =
    import ../../../../../../machine-configuration/browsers/chrome/chrome-for-testing-package.nix
      {
        inherit pkgs;
      };
}

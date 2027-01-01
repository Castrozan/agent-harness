{ config, pkgs, ... }: {
  xdg.configFile."wellput/config.json".source = config.lib.file.mkOutOfStoreSymlink (
    pkgs.liveCheckoutPath ./config.json
  );
}

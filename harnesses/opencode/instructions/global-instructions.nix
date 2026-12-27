{ config, pkgs, ... }: {
  home.file.".config/opencode/AGENTS.md".source = config.lib.file.mkOutOfStoreSymlink (
    pkgs.liveCheckoutPath ../../../agent-instructions/core-rules/core.md
  );
}

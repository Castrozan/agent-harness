{ config, pkgs, ... }: {
  home.file.".pi/agent/AGENTS.md".source = config.lib.file.mkOutOfStoreSymlink (
    pkgs.liveCheckoutPath ../../agent-instructions/core-rules/core.md
  );
}

{ config, pkgs, ... }: {
  home.file.".grok/AGENTS.md".source = config.lib.file.mkOutOfStoreSymlink (
    pkgs.liveCheckoutPath ../../agent-instructions/core-rules/core.md
  );
}

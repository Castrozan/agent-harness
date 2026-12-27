{ config, pkgs, ... }: {
  home.file.".codex/AGENTS.md".source = config.lib.file.mkOutOfStoreSymlink (
    pkgs.liveCheckoutPath ../../agent-instructions/core-rules/core.md
  );
}

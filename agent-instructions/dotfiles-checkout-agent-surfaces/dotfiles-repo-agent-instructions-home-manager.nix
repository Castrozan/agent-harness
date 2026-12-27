{ config, pkgs, ... }: {
  home.file.".dotfiles/AGENTS.md".source = config.lib.file.mkOutOfStoreSymlink (
    pkgs.liveCheckoutPath ../project-context/dotfiles-agent-instructions.md
  );
}

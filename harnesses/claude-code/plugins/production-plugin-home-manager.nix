{ config, ... }:
{
  imports = [ ../../../agent-instructions/production-plugin/home-manager.nix ];

  home.file.".claude/skills/dotfiles".source =
    config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/.local/share/agent-plugins/dotfiles/plugin";
}

{
  pkgs,
  lib,
  homeDirectory,
}:
import ../../agent-instructions/interactive-session { inherit pkgs lib; } {
  joinedPath = "${homeDirectory}/.pi/dotfiles/interactive-reply-rules.md";
  sources = [ ../../agent-instructions/interactive-communication.md ];
}

{
  pkgs,
  lib,
  homeDirectory,
}:
import ../../../agent-instructions/interactive-session { inherit pkgs lib; } {
  joinedPath = "${homeDirectory}/.config/opencode/interactive-session-instructions.md";
  sources = [
    ../../../agent-instructions/interactive-communication.md
    ../../../agent-instructions/core-rules/servant-identity.md
  ];
}

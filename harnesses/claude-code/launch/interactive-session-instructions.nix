{
  pkgs,
  lib,
  homeDirectory,
}:
import ../../../agent-instructions/interactive-session { inherit pkgs lib; } {
  joinedPath = "${homeDirectory}/.claude/interactive-session-system-prompt.md";
  sources = [
    ../../../agent-instructions/interactive-communication.md
    ../../../agent-instructions/core-rules/servant-identity.md
    ./reply-styling.md
  ];
}

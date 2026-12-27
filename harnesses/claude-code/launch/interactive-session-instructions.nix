{
  pkgs,
  lib,
  homeDirectory,
  crayonGuide,
}:
import ../../../agent-instructions/interactive-session { inherit pkgs lib; } {
  joinedPath = "${homeDirectory}/.claude/interactive-session-system-prompt.md";
  sources = [
    ./interactive-tool-usage.md
    ../../../agent-instructions/interactive-communication.md
    ../../../agent-instructions/core-rules/adaptive-implementation-delivery-process.md
    ../../../agent-instructions/core-rules/servant-identity.md
    crayonGuide
  ];
}

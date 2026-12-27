{
  pkgs,
  lib,
  homeDirectory,
}:
import ../../agent-instructions/interactive-session { inherit pkgs lib; } {
  joinedPath = "${homeDirectory}/.codex/interactive-session-instructions.md";
  sources = [
    ../../agent-instructions/interactive-communication.md
    ../../agent-instructions/core-rules/servant-identity.md
    ./session-title-instructions.md
  ];
}

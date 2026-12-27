{
  pkgs,
  lib,
  hostname,
}:
let
  folderScopedToolsFile =
    ../../../private-configuration/machines + "/${hostname}/folder-scoped-tools.json";
in
lib.optionalAttrs (builtins.pathExists folderScopedToolsFile) {
  FOLDER_SCOPED_TOOLS_FILE = pkgs.liveCheckoutPath folderScopedToolsFile;
  FOLDER_SCOPED_TOOLS_JQ = "${pkgs.jq}/bin/jq";
}

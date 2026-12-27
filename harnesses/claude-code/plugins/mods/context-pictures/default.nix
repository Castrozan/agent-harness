{ pkgs }:
let
  inherit (pkgs) lib;

  pxpipe = import ./pxpipe-package.nix { inherit pkgs lib; };

  largeLetterPages = {
    stripCols = 173;
    style = {
      font = "jetbrains-mono-14";
      cellHBonus = 4;
      aa = true;
    };
    historyStyle = { };
  };

  pageProfiles = {
    claude-opus-5-6 = {
      stripCols = 260;
      style = {
        cellWBonus = 1;
        cellHBonus = 4;
      };
      historyStyle = { };
    };
    claude-opus-5-5 = largeLetterPages;
    claude-fable-5-2 = largeLetterPages;
    claude-sonnet-5-5 = largeLetterPages;
  };

  pictureService = pkgs.writeShellScript "context-picture-service" ''
    export PXPIPE_SOURCE_DIRECTORY=${pxpipe}/libexec/pxpipe/src
    export PXPIPE_MODELS=${lib.concatStringsSep "," (builtins.attrNames pageProfiles)}
    export PXPIPE_GPT_PROFILES=${lib.escapeShellArg (builtins.toJSON pageProfiles)}
    exec ${lib.getExe pkgs.bun} --no-install ${pkgs.liveCheckoutPath ./service/picture-service.ts} "$@"
  '';
in
pkgs.runCommandLocal "context-pictures-mod" { } ''
  mkdir $out
  cp -R ${./.claude-plugin} $out/.claude-plugin
  cp -R ${./hooks} $out/hooks
  chmod -R u+w $out
  substituteInPlace $out/hooks/register.ts --replace-fail @pictureService@ ${pictureService}
''

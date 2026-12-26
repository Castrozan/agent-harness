{ pkgs }:
let
  hexCommand =
    if pkgs.stdenv.hostPlatform.isDarwin then "/Applications/Hex.app/Contents/MacOS/hex" else "hex";
in
pkgs.runCommand "hex-dictation-mod" { } ''
  mkdir -p $out
  cp -R ${./.claude-plugin} $out/.claude-plugin
  cp -R ${./hooks} $out/hooks
  chmod -R u+w $out
  substituteInPlace $out/hooks/register.ts --replace-fail '@hexCommand@' '${hexCommand}'
''

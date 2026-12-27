{ pkgs }:
let
  hexDictation = if pkgs.stdenv.hostPlatform.isDarwin then "hex-dictation" else "hex dictation";
in
pkgs.runCommand "hex-dictation-mod" { } ''
  mkdir -p $out
  cp -R ${./.claude-plugin} $out/.claude-plugin
  cp -R ${./hooks} $out/hooks
  chmod -R u+w $out
  substituteInPlace $out/hooks/register.ts --replace-fail '@hexDictation@' '${hexDictation}'
''

{ pkgs }:
let
  hexDictation = if pkgs.stdenv.hostPlatform.isDarwin then "hex-dictation" else "hex dictation";
  startWhileSpaceHeld =
    if pkgs.stdenv.hostPlatform.isDarwin then
      "${import ../../../../../../machine-configuration/voice/start-while-space-held { inherit pkgs; }}/bin/start-while-space-held"
    else
      "";
in
pkgs.runCommand "hex-dictation-mod" { } ''
  mkdir -p $out
  cp -R ${./.claude-plugin} $out/.claude-plugin
  cp -R ${./hooks} $out/hooks
  chmod -R u+w $out
  substituteInPlace $out/hooks/register.ts --replace-fail '@hexDictation@' '${hexDictation}' \
    --replace-fail '@startWhileSpaceHeld@' '${startWhileSpaceHeld}'
''

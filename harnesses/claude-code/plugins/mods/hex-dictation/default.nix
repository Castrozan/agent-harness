{ pkgs }:
let
  recorder =
    if pkgs.stdenv.hostPlatform.isDarwin then "${pkgs.sox}/bin/sox" else "${pkgs.ffmpeg}/bin/ffmpeg";
in
pkgs.runCommand "hex-dictation-mod" { } ''
  mkdir -p $out
  cp -R ${./.claude-plugin} $out/.claude-plugin
  cp -R ${./hooks} $out/hooks
  chmod -R u+w $out
  substituteInPlace $out/hooks/register.ts \
    --replace-fail '@python@' '${pkgs.python312}/bin/python3' \
    --replace-fail '@liveDictation@' '${./scripts}/live_dictation.py' \
    --replace-fail '@recorder@' '${recorder}'
''

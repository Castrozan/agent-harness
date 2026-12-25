{ pkgs, latest, ... }:
let
  three = pkgs.fetchzip {
    url = "https://registry.npmjs.org/three/-/three-0.188.0.tgz";
    hash = "sha256-nmdQn2XXbx8PEFrIsIIivZrUuhRgfC/2mPSQTGRknPQ=";
  };
  antonFont = pkgs.fetchurl {
    url = "https://raw.githubusercontent.com/google/fonts/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl/anton/Anton-Regular.ttf";
    hash = "sha256-pLo6kjUOuwMdoMtHYwrEnrJlCCyhvARQRC9Kg6uUfKs=";
  };
  fonts = pkgs.runCommand "code-video-fonts" { } ''
    install -Dm444 ${antonFont} $out/Anton-Regular.ttf
  '';
  chromeExecutable =
    if pkgs.stdenv.isDarwin then
      "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    else
      "${latest.google-chrome}/bin/google-chrome-stable";
in
{
  home.packages = [
    (pkgs.writeShellScriptBin "code-video" ''
      export CODE_VIDEO_THREE=${three}
      export CODE_VIDEO_FONTS=${fonts}
      export CODE_VIDEO_CHROME="${chromeExecutable}"
      export CODE_VIDEO_FFMPEG=${pkgs.ffmpeg}/bin/ffmpeg
      export CODE_VIDEO_FFPROBE=${pkgs.ffmpeg}/bin/ffprobe
      exec ${pkgs.python312}/bin/python3 ${../scripts}/code_video/code_video_cli.py "$@"
    '')
  ];
}

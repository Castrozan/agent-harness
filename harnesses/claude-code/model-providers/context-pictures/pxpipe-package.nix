{ pkgs, lib }:
let
  pxpipeRelease = "0.18.4";
  pxpipeCommit = "c47b415e8ce19b6b777c375112a6ccd3e5204700";

  gptTokenizerVersion = "4.1.2";
  gptTokenizerTarball = pkgs.fetchurl {
    url = "https://registry.npmjs.org/gpt-tokenizer/-/gpt-tokenizer-${gptTokenizerVersion}.tgz";
    hash = "sha512-5GwcLcZd6IqCdrGTTPcoKqbJk8cCWHHsoTHR/uQGZKT29CFcnJEg69qisGbKesQpzxRq9yQO4lBgsaZ8SawcGQ==";
  };
in
pkgs.stdenvNoCC.mkDerivation {
  pname = "pxpipe";
  version = "${pxpipeRelease}-${builtins.substring 0 7 pxpipeCommit}";

  src = pkgs.fetchFromGitHub {
    owner = "teamchong";
    repo = "pxpipe";
    rev = pxpipeCommit;
    hash = "sha256-Kg5TD/816VyKwzcf5xc7xUNHzmWHBvccT9H/9fDveJ0=";
  };

  nativeBuildInputs = [ pkgs.makeWrapper ];

  dontConfigure = true;
  dontBuild = true;

  installPhase = ''
    runHook preInstall

    applicationDirectory="$out/libexec/pxpipe"
    tokenizerDirectory="$applicationDirectory/node_modules/gpt-tokenizer"
    mkdir -p "$tokenizerDirectory"
    cp -r src package.json "$applicationDirectory/"
    tar -xzf ${gptTokenizerTarball} --strip-components=1 -C "$tokenizerDirectory"

    makeWrapper ${lib.getExe pkgs.bun} "$out/bin/pxpipe" \
      --add-flags "--no-install $applicationDirectory/src/node.ts"

    runHook postInstall
  '';

  meta = {
    description = "Proxy that renders old Claude Code context as picture pages to cut input tokens";
    homepage = "https://github.com/teamchong/pxpipe";
    license = lib.licenses.mit;
    platforms = [
      "aarch64-darwin"
      "x86_64-linux"
    ];
    mainProgram = "pxpipe";
  };
}

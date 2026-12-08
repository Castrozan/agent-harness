{
  config,
  inputs,
  pkgs,
  ...
}:
let
  indexName = "knowledge";

  collections.dotfiles = {
    path = "${config.home.homeDirectory}/.dotfiles";
    ignoredRelativePaths = [ "HEARTBEAT.md" ];
  };

  embeddingModel = pkgs.fetchurl {
    name = "embeddinggemma-300M-Q8_0.gguf";
    url = "https://huggingface.co/ggml-org/embeddinggemma-300M-GGUF/resolve/0f741b5a6585bd53aeb15cd1372c56f2a0f65e12/embeddinggemma-300M-Q8_0.gguf";
    sha256 = "b5ce9d77a3fc4b3b39ccb5643c36777911cc4eb46a66962eadfa3f5f60490d63";
  };

  settings = pkgs.writeText "knowledge-search-settings.json" (
    builtins.toJSON {
      inherit indexName collections;
      embeddingModel = "${embeddingModel}";
      qmdExecutable = "${inputs.qmd.packages.${pkgs.stdenv.hostPlatform.system}.default}/bin/qmd";
      concurrentSearches = 2;
    }
  );

  knowledgeSearch = pkgs.writeShellScriptBin "knowledge-search" ''
    export PYTHONPATH=${./scripts}
    exec ${pkgs.python312}/bin/python3 -P ${./scripts}/knowledge_search.py ${settings} "$@"
  '';
in
{
  home.packages = [ knowledgeSearch ];
}

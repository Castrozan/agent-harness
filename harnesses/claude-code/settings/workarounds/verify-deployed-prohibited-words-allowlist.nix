{ pkgs }:
pkgs.writeShellScriptBin "verify-deployed-prohibited-words-allowlist" ''
  export PATH=${pkgs.nix}/bin:$PATH
  exec ${pkgs.python312}/bin/python3 ${pkgs.liveCheckoutPath ./verify_deployed_prohibited_words_allowlist.py} "$@"
''

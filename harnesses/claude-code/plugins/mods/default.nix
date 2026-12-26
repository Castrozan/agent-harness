{ pkgs }:
let
  inherit (pkgs) lib;

  privateDictationTermsPath = ../../../../../private-configuration/agent-harness/dictation-terms.nix;
  privateDictationTerms = lib.optionals (builtins.pathExists privateDictationTermsPath) (
    import privateDictationTermsPath
  );

  interactiveSessionModSources = {
    cache-tax = pkgs.applyPatches {
      name = "cache-tax-without-transcript-messages";
      src = pkgs.fetchFromGitHub {
        owner = "Castrozan";
        repo = "cache-tax";
        rev = "2e3796e2964f8d9c0afd647f767d46243d5a11c2";
        hash = "sha256-f713CgpvxI2SQLCRWt65q+e69dSCongxQJRSweAjTQ0=";
      };
      patches = [ ./cache-tax-silence-transcript-messages.patch ];
    };
    crayon = pkgs.applyPatches {
      name = "crayon-without-fullscreen-reply-gap";
      src = pkgs.fetchFromGitHub {
        owner = "Castrozan";
        repo = "cc-crayon";
        rev = "a8ceb447b4a88fe0b55497f29856623479ba95fa";
        hash = "sha256-uG5Ar0onbU5cjVkNRcuTQjE8/b/g2B6TCztwyyuN3HI=";
      };
      patches = [ ./crayon-leave-first-fullscreen-draw-to-engine.patch ];
    };
    image-view = pkgs.fetchFromGitHub {
      owner = "jarrodwatts";
      repo = "claude-image-view";
      rev = "370b8e7bc0708bebe9762e63534f7ca18bc3e802";
      hash = "sha256-cH2yGtD5k/zmOCE5WK8s9DoFicUnrCdzqfmp/GGoJW4=";
    };
    airquote = pkgs.applyPatches {
      name = "airquote-hearing-hex-dictation";
      src = pkgs.fetchFromGitHub {
        owner = "Castrozan";
        repo = "airquote";
        rev = "9d3a1cbf676707b110e8c5d638700c1fe627d6b1";
        hash = "sha256-j1xfp8n9WHEzghiTcRittVN+EWZY2BSsob4ncX033gY=";
      };
      patches = [ ./airquote-hex-dictation.patch ];
    };
    hex-dictation = import ./hex-dictation { inherit pkgs; };
    context-pictures = import ./context-pictures { inherit pkgs; };
  };
in
{
  interactiveSessionModsDirectory = pkgs.linkFarm "claude-interactive-session-mods" interactiveSessionModSources;

  managedSessionModsDirectory = pkgs.linkFarm "claude-managed-session-mods" (
    interactiveSessionModSources
    // {
      crayon = pkgs.applyPatches {
        name = "crayon-managed-hooks";
        src = interactiveSessionModSources.crayon;
        patches = [ ./crayon-managed-hooks.patch ];
      };
      cache-tax = pkgs.applyPatches {
        name = "cache-tax-managed-hooks";
        src = interactiveSessionModSources.cache-tax;
        patches = [ ./cache-tax-managed-hooks.patch ];
      };
    }
  );

  crayonGuideWithheldBySecDefault =
    pkgs.runCommand "crayon-guide-withheld-by-sec-default" { nativeBuildInputs = [ pkgs.python312 ]; }
      ''
        python3 - ${interactiveSessionModSources.crayon}/hooks/text.ts > $out <<'EOF'
        import re, sys
        guide = re.search(r"export const GUIDE = `((?:\\.|[^`\\])*)`", open(sys.argv[1]).read()).group(1)
        assert guide.startswith("# Rich terminal styling (crayon)")
        sys.stdout.write(guide.replace("\\`", "`") + "\n")
        EOF
      '';

  interactiveSessionPluginConfigs."airquote@inline".options = {
    instructions = "chise and kira are the speaker's computers. Speech recognition often mishears chise as GC, cheese, Chisa, Xiz or X. When the sentence is about a computer, write chise.";
    dictionary = lib.concatStringsSep ", " (
      [
        "Claude Code"
        "Codex"
        "OpenCode"
        "herdr"
        "clawde"
        "Nix"
        "nixpkgs"
        "NixOS"
        "nix-darwin"
        "home-manager"
        "agenix"
        "flake"
        "dotfiles"
        "worktree"
        "kira"
        "chise"
        "rin"
        "Todoist"
        "Obsidian"
        "Quickshell"
        "Neovim"
        "LazyVim"
        "Cache Tax"
        "crayon"
        "Airquote"
      ]
      ++ privateDictationTerms
    );
  };
}

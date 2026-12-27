{ pkgs }:
let
  wellputSource = import ./wellput-plugin/upstream.nix { inherit pkgs; };
  improveSource = import ./interactive-skill-catalog/improve-upstream.nix { inherit pkgs; };
  skillsShippedAsWritten = [ "${improveSource}/skills/improve" ];
  evaluationDirectory = ../quality/evaluations;
  projectionModules = pkgs.lib.fileset.toSource {
    root = evaluationDirectory;
    fileset = pkgs.lib.fileset.fileFilter (file: file.hasExt "py") (
      evaluationDirectory + "/instructions"
    );
  };
  python = pkgs.python312.withPackages (
    import (evaluationDirectory + "/instructions/python-packages.nix")
  );
  storePathContaining =
    location:
    let
      storeRelativeLocation = pkgs.lib.removePrefix "${builtins.storeDir}/" location;
    in
    if storeRelativeLocation == location then
      null
    else
      "${builtins.storeDir}/${builtins.head (pkgs.lib.splitString "/" storeRelativeLocation)}";
  checkoutStorePath = storePathContaining (toString ./.);
  withoutCheckoutRevision =
    text:
    if checkoutStorePath == null then
      text
    else
      builtins.replaceStrings [ "${checkoutStorePath}/" ] [ "/checkout/" ] text;
  checkoutRevisionIndependentManifest =
    manifest:
    manifest
    // {
      destinations = pkgs.lib.mapAttrs' (
        source: pkgs.lib.nameValuePair (withoutCheckoutRevision source)
      ) manifest.destinations;
    }
    // pkgs.lib.optionalAttrs (manifest ? canonicalDirectory) {
      canonicalDirectory = withoutCheckoutRevision manifest.canonicalDirectory;
    }
    // pkgs.lib.optionalAttrs (manifest ? documents) {
      documents = map (
        document:
        document
        // {
          source = withoutCheckoutRevision document.source;
          text = withoutCheckoutRevision document.text;
        }
      ) manifest.documents;
    };
  project =
    name: manifest:
    let
      usesReplyFormats =
        if manifest ? sourceDirectory then
          toString manifest.sourceDirectory == "${wellputSource}/skills/wellput"
        else
          builtins.any (document: pkgs.lib.hasInfix "{{reply_format}}" document.text) manifest.documents;
    in
    pkgs.runCommandLocal name
      {
        nativeBuildInputs = [ python ];
        PYTHONPATH = projectionModules;
        manifestFile = pkgs.writeText "${name}-manifest.json" (
          builtins.toJSON (
            checkoutRevisionIndependentManifest manifest
            // pkgs.lib.optionalAttrs usesReplyFormats {
              replyFormatConfiguration = builtins.fromJSON (builtins.readFile "${wellputSource}/wellput.json");
            }
          )
        );
      }
      ''
        python ${projectionModules}/instructions/instruction_projection.py "$manifestFile" "$out"
      '';
in
{
  inherit python;

  interactiveDestinations =
    { coreInstructionFile }:
    {
      "${toString ./core-rules/core.md}" = coreInstructionFile;
    };

  instructionFile =
    {
      name,
      sources,
      deployed ? null,
      destinations,
    }:
    project name {
      inherit deployed destinations;
      documents = map (source: {
        source = toString source;
        text = builtins.readFile source;
      }) sources;
    };

  instructionText =
    {
      name,
      text,
      deployed,
      destinations,
    }:
    project name {
      inherit deployed destinations;
      documents = [
        {
          source = deployed;
          inherit text;
        }
      ];
    };

  skillDirectory =
    {
      source,
      deployed,
      destinations,
    }:
    if builtins.elem (toString source) skillsShippedAsWritten then
      source
    else
      project "${builtins.baseNameOf source}-instruction-skill" {
        inherit deployed destinations;
        sourceDirectory = source;
        canonicalDirectory = toString source;
      };
}

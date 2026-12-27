{ pkgs, lib }:
let
  wellputSource = import ../agent-instructions/wellput-plugin/upstream.nix { inherit pkgs; };

  listHookScriptsRecursively = import ./list-hook-scripts-recursively.nix { inherit lib; };

  installCommandsForHookDirectory =
    hookDirectory:
    lib.concatMapStringsSep "\n" (
      entry:
      ''install -m 0644 ${
        hookDirectory + "/${entry.relativePathToHooksRoot}"
      } "$out/${entry.flatDeploymentFilename}"''
    ) (listHookScriptsRecursively hookDirectory);

  hookPython = pkgs.python312.withPackages (pythonPackages: [
    pythonPackages.websockets
  ]);

  hookRunnerSource = pkgs.replaceVars ./compiled-runner/run_hook.c {
    pythonEnvironment = hookPython;
    codeShapeRuff = lib.getExe pkgs.ruff;
    codeShapeBiome = lib.getExe pkgs.biome;
    codeShapeAstGrep = lib.getExe pkgs.ast-grep;
    wellputReplyHook = "${wellputSource}/hooks/reply_hook.py";
  };

  servantsDomainDirectory = ../servants;
in
pkgs.runCommandCC "agent-hook-scripts" { preferLocalBuild = true; } ''
  mkdir -p "$out"
  ${installCommandsForHookDirectory ./runtime}
  ${installCommandsForHookDirectory ./integrations/opencode/policy-transport}
  substituteInPlace "$out/servant_identity_handler.py" \
    --replace-fail "@servantsDomainDirectory@" "${servantsDomainDirectory}"
  ${hookPython}/bin/python3 -I -S -B ${./compiled-runner/embed_python_modules.py} \
    "$out" "${hookPython}/${pkgs.python312.sitePackages}" embedded_python_modules.c
  $CC -O2 -I${pkgs.python312}/include/python3.12 \
    ${hookRunnerSource} embedded_python_modules.c \
    -L${pkgs.python312}/lib -lpython3.12 -o "$out/run-hook"
''

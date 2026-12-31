{ pkgs, lib }:
let
  python = pkgs.python312;

  hookPython = python.withPackages (pythonPackages: [
    pythonPackages.websockets
  ]);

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

  liveRootDirectories = [
    ./runtime
    ./integrations/opencode/policy-transport
    ../servants
  ];

  liveRootArguments = lib.escapeShellArgs (
    map (directory: "${directory}=${pkgs.liveCheckoutPath directory}") liveRootDirectories
  );

  pythonRuntimeObject = pkgs.callPackage ./compiled-runner/python-runtime-object.nix {
    inherit python;
  };

  hookRunnerSource = pkgs.replaceVars ./compiled-runner/run_hook.c {
    pythonEnvironment = hookPython;
    codeShapeRuff = lib.getExe pkgs.ruff;
    codeShapeBiome = lib.getExe pkgs.biome;
    codeShapeAstGrep = lib.getExe pkgs.ast-grep;
    wellputReplyHook = "${wellputSource}/hooks/reply_hook.py";
  };

  platformLinkerFlags =
    if pkgs.stdenv.hostPlatform.isDarwin then
      "-Wl,-dead_strip -Wl,-export_dynamic -framework CoreFoundation"
    else
      "-rdynamic -lm -lpthread -lutil";
in
pkgs.runCommandCC "agent-hook-scripts" { preferLocalBuild = true; } ''
  mkdir -p "$out"
  ${installCommandsForHookDirectory ./runtime}
  ${installCommandsForHookDirectory ./integrations/opencode/policy-transport}

  ${hookPython}/bin/python3 -I -S -B ${./compiled-runner}/embed_python_modules.py \
    "$out" "${hookPython}/${python.sitePackages}" embedded_python_modules.c ${liveRootArguments}

  $CC -O0 -I${python}/include/python3.12 -c embedded_python_modules.c
  $CC -O2 -DHOOK_RUNNER_PATH="\"$out/run-hook\"" \
    -I${./compiled-runner} -I${python}/include/python3.12 \
    ${hookRunnerSource} embedded_python_modules.o ${pythonRuntimeObject} \
    ${platformLinkerFlags} -ldl -o "$out/hook-runner"
  $CC -O2 -Wall -Werror -DINTERPRETER_PATH="\"$out/hook-runner\"" \
    -DBUILD_IDENTITY="\"$(basename "$out")\"" \
    ${./compiled-runner/run_hook_client.c} -o "$out/run-hook"
''

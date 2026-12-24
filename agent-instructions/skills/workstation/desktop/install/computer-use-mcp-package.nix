{ pkgs }:
let
  protocolTestPython = pkgs.python312.withPackages (packages: [ packages.mcp ]);
in
pkgs.buildNpmPackage {
  pname = "desktop-computer-use";
  version = "8.0.1";
  nodejs = pkgs.nodejs_22;
  src = pkgs.lib.fileset.toSource {
    root = ./.;
    fileset = pkgs.lib.fileset.unions [
      ./package.json
      ./package-lock.json
    ];
  };
  npmDepsHash = "sha256-lUIHOKVRO0o3DFZNDLdPcWSeUeJW62ySJs9oxmtVufc=";
  npmFlags = [ "--ignore-scripts" ];
  dontNpmBuild = true;
  dontNpmInstall = true;
  nativeBuildInputs = [ pkgs.makeWrapper ];

  installPhase = ''
    runHook preInstall
    mkdir -p "$out/lib/desktop-computer-use"
    rm -r node_modules/{.bin,@anthropic-ai,playwright,playwright-core}
    cp -R node_modules "$out/lib/desktop-computer-use/"
    substituteInPlace "$out/lib/desktop-computer-use/node_modules/@zavora-ai/computer-use-mcp/dist/session/background-mode.js" \
      --replace-fail "mode: 'background', locked: true" "mode: 'background', locked: false"
    makeWrapper ${pkgs.nodejs_22}/bin/node "$out/bin/desktop-computer-use" \
      --add-flags "$out/lib/desktop-computer-use/node_modules/@zavora-ai/computer-use-mcp/dist/server.js" \
      --set COMPUTER_USE_PROFILE ax \
      --set COMPUTER_USE_MODE background \
      --set COMPUTER_USE_STATUS_CARD false \
      --set COMPUTER_USE_AUTH_HANDOFF off \
      --set COMPUTER_USE_TAKEOVER false \
      --set COMPUTER_USE_KEEP_AWAKE false \
      --set COMPUTER_USE_USER_IDLE_MS 0
    runHook postInstall
  '';

  doInstallCheck = true;
  installCheckPhase = ''
    ${pkgs.nodejs_22}/bin/node --input-type=module -e 'import {loadNative} from "'$out'/lib/desktop-computer-use/node_modules/@zavora-ai/computer-use-mcp/dist/native.js"; if (typeof loadNative().takeScreenshot !== "function") process.exit(1);'
    ${protocolTestPython}/bin/python3 ${./__tests__/mcp-smoke.py} "$out/bin/desktop-computer-use" doctor screenshot get_ui_tree click click_element run_steps set_mode type
  '';

  meta = {
    description = "Native macOS desktop control over MCP";
    homepage = "https://github.com/zavora-ai/computer-use-mcp";
    license = pkgs.lib.licenses.mit;
    platforms = pkgs.lib.platforms.darwin;
    mainProgram = "desktop-computer-use";
  };
}

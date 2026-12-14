{ pkgs }:
rec {
  compileBytecode = directory: "${pkgs.python312}/bin/python3 -m compileall -q ${directory}";

  withPrebuiltBytecode =
    name: source:
    pkgs.runCommandLocal name { } ''
      cp -r ${source} "$out"
      chmod -R u+w "$out"
      ${compileBytecode "$out"}
    '';
}

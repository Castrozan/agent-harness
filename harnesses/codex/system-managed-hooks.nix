{
  pkgs,
  lib,
  hostname,
  isDarwin ? false,
  ...
}:
let
  hooks = import ../../agent-instructions/rulesync/hooks {
    inherit
      pkgs
      lib
      hostname
      isDarwin
      ;
  };
  python = pkgs.python312.withPackages (packages: [ packages.tomli-w ]);
  hookScripts = import ../../hooks/flat-hook-scripts-directory.nix { inherit pkgs lib; };
  codexManagedHooksRequirements = pkgs.runCommand "codex-managed-requirements.toml" { } ''
    substitute ${hooks}/codexcli/.codex/hooks.json hooks.json \
      --replace-fail "${hookScripts}/" "/etc/codex/hooks/"
    ${python}/bin/python3 ${../../agent-instructions/rulesync/hooks/codex_requirements.py} \
      < hooks.json > "$out"
  '';
in
{
  environment.etc."codex/requirements.toml".source = codexManagedHooksRequirements;
  environment.etc."codex/hooks".source = hookScripts;
  environment.etc."codex/rex-resume".source = pkgs.writeShellScript "codex-rex-resume" ''
    exec ${pkgs.python312}/bin/python3 ${hookScripts}/codex_rex_resume_handler.py "$@"
  '';
}

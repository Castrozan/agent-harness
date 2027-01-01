{
  inputs,
  lib,
  pkgs,
  hostname,
  config,
  ...
}:
let
  inherit (config.home) homeDirectory;
  inherit (pkgs.stdenv.hostPlatform) isLinux isDarwin;
  agentDirectory = "${homeDirectory}/clawde/steward";
  settingsFile = "clawde/steward/cycle-settings.json";
  machineLocalEntrypointOwner = "chise";

  rebuild =
    import
      ../../../../../../machine-configuration/operating-system/package-management/system-rebuild/scripts/rebuild
      {
        inherit inputs pkgs hostname;
      };

  settings = {
    repository = "${homeDirectory}/.dotfiles";
    entrypoint =
      if hostname == machineLocalEntrypointOwner then "${homeDirectory}/zanoni-system" else null;
    configuration_attribute =
      if isDarwin then
        "darwinConfigurations.${hostname}.system"
      else
        "nixosConfigurations.${hostname}.config.system.build.toplevel";
    state_directory = "${agentDirectory}/state/cycle";
    job_isolation = if isLinux then "systemd-scope" else "darwin-background";
    inbox_directory = "${agentDirectory}/inbox";
    nix_binary = "/run/current-system/sw/bin/nix";
    rebuild_command = "${rebuild}/bin/rebuild";
  };

  source = pkgs.runCommand "steward-cycle-source" { } ''
    mkdir -p $out
    cp ${./scripts}/*.py $out/
    cd $out && ${pkgs.python312}/bin/python3 -B -c "import steward_cycle"
  '';

  stewardCycleTools = [
    pkgs.git
    pkgs.openssh
    pkgs.coreutils
  ]
  ++ lib.optional isLinux pkgs.systemd;
  platformCommandDirectories = if isLinux then "/run/wrappers/bin" else "/usr/sbin:/usr/bin:/bin";

  stewardCycle = pkgs.writeShellScriptBin "steward-cycle" ''
    export PATH="${lib.makeBinPath stewardCycleTools}:${platformCommandDirectories}''${PATH:+:$PATH}"
    export STEWARD_CYCLE_SETTINGS=${lib.escapeShellArg "${homeDirectory}/${settingsFile}"}
    exec ${pkgs.python312}/bin/python3 ${source}/steward_cycle.py "$@"
  '';

in
{
  home = {
    packages = [ stewardCycle ];
    file.${settingsFile}.text = builtins.toJSON settings;
  };

  clawde.agents.steward = {
    launchOnTrigger = true;
    launchGateIntervalSeconds = 300;
    heartbeatGateCommand = ''
      ${stewardCycle}/bin/steward-cycle run >/dev/null 2>&1
      clawde-heartbeat-change-gate --label steward --retries-while-pending 1 --probe ${lib.escapeShellArg "${stewardCycle}/bin/steward-cycle attention"}
    '';
    heartbeatPrompt = builtins.readFile ./run-once-prompt.md;
    personality = "\n" + builtins.readFile ./agent-instructions.md;
  };
}

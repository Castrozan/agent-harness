{
  pkgs,
  hostname ? "",
  ...
}:
let
  servantsDomain = ./.;
  fleetMachines = import ../../machine-configuration/machines/fleet-machines.nix;
in
{
  imports = [ ./rex-names/rex-names-home-manager.nix ];

  home.packages = [
    (pkgs.writeShellScriptBin "servant-name" ''
      exec ${pkgs.python312}/bin/python3 ${servantsDomain}/servant_name.py "$@"
    '')
  ];

  xdg.configFile."servants/fleet.json".text = builtins.toJSON {
    machine = hostname;
    machines = fleetMachines;
  };
}

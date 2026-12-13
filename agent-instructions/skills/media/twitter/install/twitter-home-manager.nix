{
  pkgs,
  lib,
  config,
  ...
}:
let
  homeDir = config.home.homeDirectory;

  twitterCli = import ./default.nix {
    inherit pkgs homeDir;
  };

  digestTopics = [
    "AI coding agents, agent harnesses and LLM developer tooling"
  ];

  digestTopicArguments = lib.concatMapStringsSep " " (
    topic: "--topic ${lib.escapeShellArg topic}"
  ) digestTopics;
in
{
  home.packages = twitterCli.packages;

  systemd.user = lib.mkIf pkgs.stdenv.isLinux {
    services = {
      x-bookmarks-to-inbox = {
        Unit.Description = "Copy new X bookmarks into the reading inbox";
        Service = {
          Type = "oneshot";
          ExecStart = "${twitterCli.twikitCli}/bin/twikit-cli bookmarks-to-inbox -n 40";
          TimeoutStartSec = "10min";
          Nice = 10;
        };
      };
      x-digest = {
        Unit.Description = "Write the daily X digest notes through Grok";
        Service = {
          Type = "oneshot";
          ExecStart = "${twitterCli.xDigest}/bin/x-digest ${digestTopicArguments}";
          TimeoutStartSec = "30min";
          Nice = 10;
        };
      };
    };
    timers = {
      x-bookmarks-to-inbox = {
        Unit.Description = "Daily X bookmarks sweep into the reading inbox";
        Timer = {
          OnCalendar = "*-*-* 07:15:00 America/Sao_Paulo";
          Persistent = true;
        };
        Install.WantedBy = [ "timers.target" ];
      };
      x-digest = {
        Unit.Description = "Daily X digest in Sao Paulo morning time";
        Timer = {
          OnCalendar = "*-*-* 07:30:00 America/Sao_Paulo";
          Persistent = true;
        };
        Install.WantedBy = [ "timers.target" ];
      };
    };
  };
}

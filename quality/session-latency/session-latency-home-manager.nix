{
  pkgs,
  lib,
  config,
  inputs,
  ...
}:
let
  sessionLatency = pkgs.rustPlatform.buildRustPackage {
    pname = "session-latency";
    version = "1.0.0";
    src = lib.fileset.toSource {
      root = ./analyzer;
      fileset = lib.fileset.unions [
        ./analyzer/Cargo.toml
        ./analyzer/Cargo.lock
        ./analyzer/src
      ];
    };
    cargoLock.lockFile = ./analyzer/Cargo.lock;
    doCheck = false;
    meta.mainProgram = "session-latency";
  };

  latencyBaseline = pkgs.writeShellScriptBin "latency-baseline" ''
    exec ${pkgs.python312}/bin/python ${pkgs.liveCheckoutPath ./baselines/latency_baseline.py} "$@"
  '';

  ingestApiBaseUrl = "https://lucaszanoni.com/ingest";
  ingestProducerSecretPath = "${config.home.homeDirectory}/.secrets/ingest-producer-secret";
  publishedWindowDays = 14;
  publishHour = 3;
  publishTimeoutSeconds = 300;

  publishLauncher = pkgs.writeShellScript "session-latency-ingest-publish" ''
    set -euo pipefail
    INGEST_PRODUCER_SECRET="$(cat "${ingestProducerSecretPath}")"
    export INGEST_PRODUCER_SECRET
    export PYTHONPATH="${inputs.usage-reporting}/publishers"
    trendSnapshot="$(${pkgs.coreutils}/bin/mktemp)"
    trap '${pkgs.coreutils}/bin/rm -f "$trendSnapshot"' EXIT
    ${lib.getExe sessionLatency} --days ${toString publishedWindowDays} --snapshot > "$trendSnapshot"
    ${pkgs.python312}/bin/python ${pkgs.liveCheckoutPath ./scripts/publish_session_latency_snapshot.py} "$trendSnapshot"
  '';

  publishEnvironment = {
    INGEST_BASE_URL = ingestApiBaseUrl;
  };
in
{
  config = lib.mkMerge [
    {
      home.packages = [
        sessionLatency
        latencyBaseline
      ];
    }
    (lib.mkIf pkgs.stdenv.hostPlatform.isDarwin {
      launchd.agents.session-latency-ingest-publish = {
        enable = true;
        config = {
          Label = "com.dotfiles.session-latency-ingest-publish";
          ProgramArguments = [ "${publishLauncher}" ];
          EnvironmentVariables = publishEnvironment;
          StartCalendarInterval = [
            {
              Hour = publishHour;
              Minute = 0;
            }
          ];
          ProcessType = "Background";
          LowPriorityIO = true;
          Nice = 19;
          StandardOutPath = "/tmp/session-latency-ingest-publish.log";
          StandardErrorPath = "/tmp/session-latency-ingest-publish.log";
        };
      };
    })
    (lib.mkIf pkgs.stdenv.hostPlatform.isLinux {
      systemd.user = {
        services.session-latency-ingest-publish = {
          Unit.Description = "Publish the per-day agent session latency snapshot under its ingestion contract";
          Service = {
            Type = "oneshot";
            ExecStart = "${publishLauncher}";
            Environment = lib.mapAttrsToList (name: value: "${name}=${value}") publishEnvironment;
            TimeoutStartSec = "${toString publishTimeoutSeconds}s";
            Nice = 19;
            IOSchedulingClass = "idle";
            MemoryHigh = "512M";
          };
        };
        timers.session-latency-ingest-publish = {
          Unit.Description = "Daily agent session latency publish to the ingestion api";
          Timer = {
            OnCalendar = "*-*-* ${toString publishHour}:00:00";
            Persistent = true;
          };
          Install.WantedBy = [ "timers.target" ];
        };
      };
    })
  ];
}

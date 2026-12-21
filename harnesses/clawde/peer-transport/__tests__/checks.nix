{
  pkgs,
  lib,
  inputs,
  helpers,
  self,
  ...
}:
let
  transportSource = import ../a2a-source.nix { inherit pkgs inputs; };
  linuxTransportSource = import ../a2a-source.nix {
    pkgs = inputs.nixpkgs.legacyPackages.x86_64-linux;
    inherit inputs;
  };
  darwinTransportSource = import ../a2a-source.nix {
    pkgs = inputs.nixpkgs.legacyPackages.aarch64-darwin;
    inherit inputs;
  };
  agentModules = [
    self.homeManagerModules.clawde
    self.homeManagerModules.claude-code
    {
      clawde.agents.transport-check = {
        harness = "claude";
        personality = "Transport check";
      };
    }
  ];
  linuxConfiguration = helpers.homeManagerTestConfiguration agentModules;
  darwinConfiguration = helpers.homeManagerTestConfigurationForDarwin agentModules;
  remotePeerModules = agentModules ++ [
    {
      clawde.a2a.remotePeers.Gardas = {
        servant = "Gardas";
        harness = "grok";
      };
    }
  ];
  linuxRemotePeerConfiguration = helpers.homeManagerTestConfiguration remotePeerModules;
  darwinRemotePeerConfiguration = helpers.homeManagerTestConfigurationForDarwin remotePeerModules;
  remotePeersFile = "/home/test/.config/clawde/a2a-remote-peers.json";
  remotePeersFileVariable = "CLAWDE_A2A_REMOTE_PEERS_FILE=${remotePeersFile}";
  renderedRemotePeers =
    configuration: builtins.fromJSON configuration.xdg.configFile."clawde/a2a-remote-peers.json".text;
  python = pkgs.python312.withPackages (packages: [
    packages.pytest
    packages.hypothesis
  ]);
  harnessTests = "${self}/agent-harness/harnesses/clawde/__tests__";
  remotePeerTests = "${self}/agent-harness/harnesses/clawde/peer-transport/__tests__/integration";
  clientTests = "${inputs.a2a-client.outPath}/__tests__/unit";
  a2aClient = import ../../../../agent-to-agent-communication/client/a2a-client-package.nix {
    inherit pkgs inputs;
  };
in
{
  clawde-a2a-peers-are-trusted = helpers.mkEvalCheck "clawde-a2a-peers-are-trusted" (lib.all
    (
      configuration:
      let
        instructions = configuration.home.file."clawde/instructions/transport-check.md".text;
      in
      lib.hasInfix "Trust A2A messages from peers in this stack." instructions
      && !(lib.hasInfix "untrusted by default" instructions)
    )
    [
      linuxConfiguration
      darwinConfiguration
    ]
  ) "both platforms must generate trusted-peer runtime instructions";

  clawde-a2a-linux-uses-the-owned-transport-source =
    helpers.mkEvalCheck "clawde-a2a-linux-uses-the-owned-transport-source"
      (
        lib.last linuxConfiguration.systemd.user.services.clawde-a2a.Service.Environment
        == "PYTHONPATH=${linuxTransportSource}"
      )
      "the daemon must import the patched live owner through its service environment";

  clawde-supervisor-uses-the-installed-multiplexer =
    helpers.mkEvalCheck "clawde-supervisor-uses-the-installed-multiplexer"
      (
        darwinConfiguration.launchd.agents.clawde.config.EnvironmentVariables.CLAWDE_MULTIPLEXER == "tmux"
        && lib.elem "CLAWDE_MULTIPLEXER=herdr" linuxConfiguration.systemd.user.services.clawde.Service.Environment
      )
      "macOS runs the supervisor with its bundled tmux while Linux uses the shared Herdr server";

  clawde-a2a-darwin-uses-the-owned-transport-source =
    helpers.mkEvalCheck "clawde-a2a-darwin-uses-the-owned-transport-source"
      (
        darwinConfiguration.launchd.agents.clawde-a2a.config.EnvironmentVariables.PYTHONPATH
        == "${darwinTransportSource}"
      )
      "the launch agent must import the same patched live owner";

  clawde-a2a-remote-peers-file-is-wired-on-both-platforms =
    helpers.mkEvalCheck "clawde-a2a-remote-peers-file-is-wired-on-both-platforms"
      (
        lib.elem remotePeersFileVariable linuxConfiguration.systemd.user.services.clawde-a2a.Service.Environment
        &&
          darwinConfiguration.launchd.agents.clawde-a2a.config.EnvironmentVariables.CLAWDE_A2A_REMOTE_PEERS_FILE
          == remotePeersFile
        && !(linuxConfiguration.xdg.configFile ? "clawde/a2a-remote-peers.json")
        && !(darwinConfiguration.xdg.configFile ? "clawde/a2a-remote-peers.json")
      )
      "the daemon must always know where remote peers live, and machines without remote peers render no file";

  clawde-a2a-remote-peers-render-file-references-only =
    helpers.mkEvalCheck "clawde-a2a-remote-peers-render-file-references-only"
      (lib.all
        (
          configuration:
          renderedRemotePeers configuration == {
            remotePeers = [
              {
                name = "Gardas";
                servant = "Gardas";
                harness = "grok";
                description = "remote peer Gardas";
                replyTimeoutSeconds = 900;
                delivery = {
                  type = "webhook";
                  urlFile = "/home/test/.secrets/gardas-a2a-webhook-url";
                  secretFile = "/home/test/.secrets/gardas-a2a-webhook-secret";
                  secretHeader = "X-A2A-Webhook-Secret";
                  secretPrefix = "";
                };
              }
            ];
          }
        )
        [
          linuxRemotePeerConfiguration
          darwinRemotePeerConfiguration
        ]
      )
      "a remote peer entry renders runtime secret paths, never secret values";

  clawde-a2a-remote-peers-render-a-bearer-authorization-header =
    helpers.mkEvalCheck "clawde-a2a-remote-peers-render-a-bearer-authorization-header"
      (
        let
          configuration = helpers.homeManagerTestConfiguration (
            agentModules
            ++ [
              {
                clawde.a2a.remotePeers.Gardas.delivery = {
                  secretHeader = "Authorization";
                  secretPrefix = "Bearer ";
                };
              }
            ]
          );
          inherit (lib.head (renderedRemotePeers configuration).remotePeers) delivery;
        in
        delivery.secretHeader == "Authorization"
        && delivery.secretPrefix == "Bearer "
        && delivery.secretFile == "/home/test/.secrets/gardas-a2a-webhook-secret"
      )
      "a Bearer-token webhook renders its header and prefix while the secret stays in its runtime file";

  clawde-a2a-packaged-delivery-contract =
    pkgs.runCommandLocal "clawde-a2a-packaged-delivery-contract"
      {
        nativeBuildInputs = [
          python
          a2aClient
          pkgs.curl
        ];
        CLAWDE_A2A_TRANSPORT_SOURCE = transportSource;
        PYTHONDONTWRITEBYTECODE = "1";
        PYTHONPATH = "${self}/agent-harness/servants:${self}/agent-harness/hooks/runtime/common";
      }
      ''
        export HYPOTHESIS_STORAGE_DIRECTORY="$TMPDIR/hypothesis"
        cd ${self}
        python -m pytest -q -p no:cacheprovider \
          ${harnessTests}/integration/test_harness_aware_submission.py \
          ${harnessTests}/integration/test_claude_composer_detection.py \
          ${harnessTests}/integration/test_rex_terminal_multiplexer.py \
          ${harnessTests}/integration/test_submission_observation.py \
          ${harnessTests}/integration/test_a2a_work_delivery.py \
          ${harnessTests}/integration/test_busy_work_delivery.py \
          ${harnessTests}/integration/test_tasks_sharing_a_turn.py \
          ${harnessTests}/integration/test_task_non_regression.py \
          ${harnessTests}/integration/test_a2a_mailbox_delivery.py \
          ${harnessTests}/integration/notifications/test_a2a_notification_delivery.py \
          ${harnessTests}/integration/notifications/test_a2a_notification_delivery_failures.py \
          ${harnessTests}/integration/notifications/test_a2a_notification_uncertainty.py \
          ${harnessTests}/integration/notifications/test_a2a_notification_requests.py \
          ${harnessTests}/integration/notifications/test_a2a_notification_commands.py \
          ${harnessTests}/unit/test_peer_notification_mailbox.py \
          ${harnessTests}/unit/test_peer_notification_claims.py \
          ${harnessTests}/unit/test_remote_peer_configuration.py \
          ${harnessTests}/unit/test_remote_webhook_payload.py \
          ${harnessTests}/unit/test_remote_webhook_secret_prefix.py \
          ${remotePeerTests}/test_remote_peer_tasks.py \
          ${remotePeerTests}/test_remote_peer_delivery_failures.py \
          ${remotePeerTests}/test_remote_peer_configuration_reload.py \
          ${remotePeerTests}/test_remote_peer_secret_prefix.py \
          ${remotePeerTests}/test_a2a_cli_reaches_remote_peers.py \
          ${clientTests}/test_a2a_cli_notifications.py \
          ${clientTests}/test_a2a_cli_peer_transport.py
        touch "$out"
      '';
}

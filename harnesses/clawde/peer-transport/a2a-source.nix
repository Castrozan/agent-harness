{ pkgs, inputs }:
pkgs.applyPatches {
  name = "clawde-a2a-peer-delivery";
  src = "${inputs.clawde}/module/peer-adapters/a2a";
  patches = [
    ./patches/a2a-peer-delivery.patch
    ./patches/a2a-remote-webhook-peers.patch
    ./patches/a2a-terminal-multiplexer-port.patch
    ./patches/a2a-typing-deadline.patch
    ./patches/a2a-mid-turn-screen-reads.patch
    ./patches/a2a-finish-typed-text.patch
    ./patches/a2a-waiting-mail.patch
  ];
  postPatch = ''
    cp ${../scripts/peer_notification_mailbox.py} a2a_server/peer_notification_mailbox.py
    cp ${../scripts/peer_notification_delivery.py} a2a_server/peer_notification_delivery.py
    cp ${../scripts/peer_mail_store.py} a2a_server/peer_mail_store.py
    cp ${../scripts/claude_session.py} a2a_server/claude_session.py
    cp ${../scripts/waiting_mail_reports.py} a2a_server/fleet/waiting_mail_reports.py
    cp ${../scripts/prompt_adapter.py} a2a_server/prompt_adapter.py
    cp ${../scripts/attached_agent_backend.py} a2a_server/backends/attached_agent_backend.py
    cp -r ${../scripts/remote_peers} a2a_server/remote_peers
    cp -r ${../scripts/terminal_multiplexers} a2a_server/terminal_multiplexers
    chmod -R u+w a2a_server/remote_peers a2a_server/terminal_multiplexers
  '';
}

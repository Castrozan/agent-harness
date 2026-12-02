import http.server
import importlib
import importlib.util
import json
import os
import subprocess
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from remote_peer_daemon_requests import WEBHOOK_PATH, WEBHOOK_SECRET


class QuietThreadingHTTPServer(http.server.ThreadingHTTPServer):
    daemon_threads = True


def serve_in_background(server):
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()

    def shut_down():
        server.shutdown()
        worker.join(timeout=2)
        server.server_close()

    return shut_down


@pytest.fixture(scope="module")
def transport():
    source = os.environ.get("CLAWDE_A2A_TRANSPORT_SOURCE")
    if source is None:
        pytest.skip(
            "CLAWDE_A2A_TRANSPORT_SOURCE is supplied by the packaged transport check"
        )
    package_name = "clawde_remote_peers_under_test"
    specification = importlib.util.spec_from_file_location(
        package_name,
        Path(source) / "a2a_server" / "__init__.py",
        submodule_search_locations=[str(Path(source) / "a2a_server")],
    )
    package = importlib.util.module_from_spec(specification)
    sys.modules[package_name] = package
    specification.loader.exec_module(package)

    def module(name):
        return importlib.import_module(f"{package_name}.{name}")

    return SimpleNamespace(
        resolution=module("backends.herdr_pane_resolution"),
        registry=module("fleet.registry"),
        metadata=module("fleet.agent_metadata"),
        discovery=module("fleet.discovery"),
        router=module("fleet.request_router"),
        http=module("fleet.http_handler"),
        observation_loop=module("fleet.observation_loop"),
        directory=module("remote_peers.directory"),
        payload=module("remote_peers.webhook_payload"),
    )


def serve_fake_webhook():
    state = SimpleNamespace(
        status_code=204, redirect_location=None, on_delivery=None, deliveries=[]
    )

    class FakeWebhookHandler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            payload = json.loads(body)
            state.deliveries.append(
                SimpleNamespace(
                    path=self.path, headers=dict(self.headers), payload=payload
                )
            )
            if state.on_delivery is not None:
                state.on_delivery(payload)
            self.send_response(state.status_code)
            if state.redirect_location:
                self.send_header("Location", state.redirect_location)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, format, *args):
            return

    server = QuietThreadingHTTPServer(("127.0.0.1", 0), FakeWebhookHandler)
    state.url = f"http://127.0.0.1:{server.server_address[1]}{WEBHOOK_PATH}"
    return state, serve_in_background(server)


@pytest.fixture
def fake_webhook():
    state, shut_down = serve_fake_webhook()
    yield state
    shut_down()


@pytest.fixture
def second_fake_webhook():
    state, shut_down = serve_fake_webhook()
    yield state
    shut_down()


def answer_herdr_as_an_idle_pane(arguments):
    if arguments[:2] == ["pane", "get"]:
        pane = {"agent": "codex", "agent_status": "idle"}
        return subprocess.CompletedProcess(
            arguments, 0, json.dumps({"result": {"pane": pane}}), ""
        )
    return subprocess.CompletedProcess(arguments, 0, "", "")


@pytest.fixture
def remote_fleet(transport, fake_webhook, tmp_path, monkeypatch):
    monkeypatch.setattr(
        transport.resolution, "run_herdr_command", answer_herdr_as_an_idle_pane
    )
    pane = transport.discovery.DiscoveredAgentPane(
        "herdr-pane", "herdr-tab", "codex", "idle", "/work"
    )
    monkeypatch.setattr(
        transport.discovery, "read_agent_panes_from_the_live_fleet", lambda: [pane]
    )
    monkeypatch.setattr(
        transport.discovery,
        "read_tab_labels_by_tab_id",
        lambda: {"herdr-tab": "Gawain"},
    )
    url_file = tmp_path / "secrets" / "gardas-a2a-webhook-url"
    secret_file = tmp_path / "secrets" / "gardas-a2a-webhook-secret"
    url_file.parent.mkdir()
    url_file.write_text(f"{fake_webhook.url}\n", encoding="utf-8")
    secret_file.write_text(f"{WEBHOOK_SECRET}\n", encoding="utf-8")
    configuration_path = tmp_path / "a2a-remote-peers.json"
    reports = []
    fleet = SimpleNamespace(
        webhook=fake_webhook,
        url_file=url_file,
        secret_file=secret_file,
        configuration_path=configuration_path,
        reports=reports,
    )

    def gardas_entry(**overrides):
        delivery = {
            "type": "webhook",
            "urlFile": str(url_file),
            "secretFile": str(secret_file),
            "secretHeader": "X-Gardas-Secret",
        }
        return {
            "name": "Gardas",
            "servant": "Gardas",
            "harness": "grok",
            "description": "Grok bot",
            "delivery": delivery,
        } | overrides

    def declare(*entries):
        configuration_path.write_text(
            json.dumps({"remotePeers": list(entries)}), encoding="utf-8"
        )
        fleet.observe()

    server = QuietThreadingHTTPServer(
        ("127.0.0.1", 0), http.server.BaseHTTPRequestHandler
    )
    fleet.endpoint = f"http://127.0.0.1:{server.server_address[1]}"
    directory = transport.directory.RemotePeerDirectory(
        configuration_path,
        transport.payload.WebhookOrigin("test-host", fleet.endpoint),
        reports.append,
    )
    registry = transport.registry.AttachedAgentRegistry(
        transport.metadata.FleetAgentMetadata({}), fleet.endpoint, directory
    )
    server.RequestHandlerClass = transport.http.build_http_request_handler_class(
        transport.router.FleetRequestRouter(registry)
    )
    fleet.registry = registry
    fleet.observe = transport.observation_loop.FleetObservationLoop(
        registry
    ).run_one_pass
    fleet.gardas_entry = gardas_entry
    fleet.declare = declare
    shut_down = serve_in_background(server)
    declare(gardas_entry())
    yield fleet
    shut_down()

import json
import math
import os

import pytest
from hypothesis import given
from hypothesis import strategies as st
from remote_peers.configuration import (
    fingerprint_configuration_file,
    parse_remote_peer_configuration,
    read_remote_peer_configuration,
)
from remote_peers.peer_declaration_fields import (
    DEFAULT_AUTHENTICATION_HEADER_NAME,
    DEFAULT_REPLY_TIMEOUT_SECONDS,
    MAXIMUM_REPLY_TIMEOUT_SECONDS,
    RemotePeerConfigurationError,
)

URL_FILE = "~/.config/clawde/secrets/gardas-a2a-webhook-url"


def webhook_entry(**overrides):
    entry = {
        "name": "Gardas",
        "servant": "Gardas",
        "description": "Grok bot",
        "delivery": {
            "type": "webhook",
            "urlFile": URL_FILE,
            "secretFile": "/run/secrets/gardas-a2a-webhook-secret",
            "secretHeader": "X-Gardas-Secret",
        },
    }
    entry.update(overrides)
    return entry


def delivery_entry(**delivery_overrides):
    delivery = {"type": "webhook", "urlFile": "/run/url"} | delivery_overrides
    return webhook_entry(delivery=delivery)


def test_a_webhook_entry_becomes_a_declaration_and_optional_fields_take_defaults():
    minimal = webhook_entry(name="Minimal", servant=None, description=None)
    del minimal["delivery"]["secretFile"]
    del minimal["delivery"]["secretHeader"]
    configuration = parse_remote_peer_configuration(
        {"remotePeers": [webhook_entry(), minimal]}
    )
    full, defaulted = configuration.declarations
    assert configuration.rejected_entry_reasons == ()
    assert (full.name, full.servant, full.harness) == ("Gardas", "Gardas", "remote")
    assert full.reply_timeout_seconds == DEFAULT_REPLY_TIMEOUT_SECONDS
    assert str(full.delivery.url_file) == os.path.expanduser(URL_FILE)
    assert full.delivery.authentication_header_name == "X-Gardas-Secret"
    assert full.delivery.secret_prefix == ""
    assert defaulted.servant is None
    assert defaulted.description == "remote peer Minimal"
    assert defaulted.delivery.secret_file is None
    assert (
        defaulted.delivery.authentication_header_name
        == DEFAULT_AUTHENTICATION_HEADER_NAME
    )


def rejected_alone(entry, reason):
    return ([entry], ["sibling"], 0, reason)


@pytest.mark.parametrize(
    ("entries", "declared_descriptions", "position", "reason"),
    [
        rejected_alone(webhook_entry(name="Gar das"), "name"),
        rejected_alone(webhook_entry(name=""), "name"),
        rejected_alone(webhook_entry(servant=" "), "servant"),
        rejected_alone(webhook_entry(harness=""), "harness"),
        rejected_alone(webhook_entry(description=5), "description"),
        rejected_alone(webhook_entry(replyTimeoutSeconds=0), "replyTimeoutSeconds"),
        rejected_alone(webhook_entry(replyTimeoutSeconds=True), "replyTimeoutSeconds"),
        rejected_alone(webhook_entry(delivery={"type": "email"}), "delivery.type"),
        rejected_alone(delivery_entry(urlFile="relative/url"), "absolute"),
        rejected_alone(delivery_entry(urlFile="/nix/store/abc-url"), "Nix store"),
        rejected_alone(delivery_entry(secretHeader="X Bad: header"), "secretHeader"),
        rejected_alone(
            delivery_entry(secretPrefix="Bearer "),
            "secretPrefix needs delivery.secretFile",
        ),
        rejected_alone("not an object", "entry must be a JSON object"),
        (
            [webhook_entry(), webhook_entry(description="second")],
            ["Grok bot", "sibling"],
            1,
            "duplicate",
        ),
    ],
)
def test_an_invalid_entry_is_rejected_without_dropping_its_valid_siblings(
    entries, declared_descriptions, position, reason
):
    sibling = webhook_entry(name="Other", description="sibling")
    configuration = parse_remote_peer_configuration(
        {"remotePeers": [*entries, sibling]}
    )
    assert [
        declaration.description for declaration in configuration.declarations
    ] == declared_descriptions
    (rejection,) = configuration.rejected_entry_reasons
    assert rejection.startswith(f"remotePeers[{position}]: ")
    assert reason in rejection
    assert "Bearer" not in rejection


@pytest.mark.parametrize(
    "text", ["[]", '"x"', '{"remotePeers": {}}', "{not json", "\udcff"]
)
def test_a_malformed_document_raises_instead_of_yielding_an_empty_fleet(tmp_path, text):
    configuration_path = tmp_path / "peers.json"
    configuration_path.write_bytes(text.encode("utf-8", errors="surrogateescape"))
    with pytest.raises(RemotePeerConfigurationError):
        read_remote_peer_configuration(configuration_path)


def test_a_missing_file_is_no_peers_and_a_relinked_file_changes_its_fingerprint(
    tmp_path,
):
    missing = tmp_path / "absent.json"
    assert read_remote_peer_configuration(missing).declarations == ()
    assert fingerprint_configuration_file(missing) is None
    targets = [tmp_path / "first.json", tmp_path / "second.json"]
    for target in targets:
        target.write_text(json.dumps({"remotePeers": []}), encoding="utf-8")
        os.utime(target, ns=(1, 1))
    link = tmp_path / "peers.json"
    link.symlink_to(targets[0])
    before = fingerprint_configuration_file(link)
    link.unlink()
    link.symlink_to(targets[1])
    assert fingerprint_configuration_file(link) != before


def reply_timeout_of(timeout):
    document = {"remotePeers": [webhook_entry(replyTimeoutSeconds=timeout)]}
    configuration = parse_remote_peer_configuration(
        json.loads(json.dumps(document, allow_nan=True))
    )
    if not configuration.declarations:
        return None
    return configuration.declarations[0].reply_timeout_seconds


@given(
    st.floats(min_value=0, max_value=MAXIMUM_REPLY_TIMEOUT_SECONDS, exclude_min=True)
    | st.integers(min_value=1, max_value=int(MAXIMUM_REPLY_TIMEOUT_SECONDS))
    | st.sampled_from([math.nan, math.inf, -math.inf, 10**400])
    | st.floats(min_value=MAXIMUM_REPLY_TIMEOUT_SECONDS, exclude_min=True)
    | st.integers(min_value=int(MAXIMUM_REPLY_TIMEOUT_SECONDS) + 1)
)
def test_a_timeout_is_kept_only_when_finite_and_within_the_bound(timeout):
    within_bound = 0 < timeout <= MAXIMUM_REPLY_TIMEOUT_SECONDS
    assert reply_timeout_of(timeout) == (float(timeout) if within_bound else None)

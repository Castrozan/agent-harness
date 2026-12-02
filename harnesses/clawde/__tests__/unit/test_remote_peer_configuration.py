import json
import math
import os

import pytest
from hypothesis import given
from hypothesis import strategies as st
from remote_peers.configuration import (
    DEFAULT_REPLY_TIMEOUT_SECONDS,
    MAXIMUM_REPLY_TIMEOUT_SECONDS,
    DEFAULT_SECRET_HEADER,
    RemotePeerConfigurationError,
    fingerprint_configuration_file,
    parse_remote_peer_configuration,
    read_remote_peer_configuration,
)


def webhook_entry(**overrides):
    entry = {
        "name": "Gardas",
        "servant": "Gardas",
        "description": "Grok bot",
        "delivery": {
            "type": "webhook",
            "urlFile": "~/.config/clawde/secrets/gardas-a2a-webhook-url",
            "secretFile": "/run/secrets/gardas-a2a-webhook-secret",
            "secretHeader": "X-Gardas-Secret",
        },
    }
    entry.update(overrides)
    return entry


def test_a_webhook_entry_becomes_a_declaration_with_expanded_private_paths():
    configuration = parse_remote_peer_configuration({"remotePeers": [webhook_entry()]})
    (declaration,) = configuration.declarations
    assert configuration.rejected_entry_reasons == ()
    assert declaration.name == "Gardas"
    assert declaration.servant == "Gardas"
    assert declaration.harness == "remote"
    assert declaration.reply_timeout_seconds == DEFAULT_REPLY_TIMEOUT_SECONDS
    assert str(declaration.delivery.url_file) == os.path.expanduser(
        "~/.config/clawde/secrets/gardas-a2a-webhook-url"
    )
    assert declaration.delivery.secret_header == "X-Gardas-Secret"


def test_optional_fields_take_their_defaults():
    entry = webhook_entry(servant=None, description=None)
    del entry["delivery"]["secretFile"]
    del entry["delivery"]["secretHeader"]
    (declaration,) = parse_remote_peer_configuration(
        {"remotePeers": [entry]}
    ).declarations
    assert declaration.servant is None
    assert declaration.description == "remote peer Gardas"
    assert declaration.delivery.secret_file is None
    assert declaration.delivery.secret_header == DEFAULT_SECRET_HEADER


@pytest.mark.parametrize(
    ("entry", "reason"),
    [
        (webhook_entry(name="Gar das"), "name"),
        (webhook_entry(name=""), "name"),
        (webhook_entry(replyTimeoutSeconds=0), "replyTimeoutSeconds"),
        (webhook_entry(replyTimeoutSeconds=True), "replyTimeoutSeconds"),
        (webhook_entry(delivery={"type": "email"}), "delivery.type"),
        (
            webhook_entry(delivery={"type": "webhook", "urlFile": "relative/url"}),
            "absolute",
        ),
        (
            webhook_entry(
                delivery={"type": "webhook", "urlFile": "/nix/store/abc-url"}
            ),
            "Nix store",
        ),
        (
            webhook_entry(
                delivery={
                    "type": "webhook",
                    "urlFile": "/run/url",
                    "secretHeader": "X Bad: header",
                }
            ),
            "secretHeader",
        ),
    ],
)
def test_an_invalid_entry_is_rejected_without_dropping_its_valid_siblings(
    entry, reason
):
    sibling = webhook_entry(name="Other")
    configuration = parse_remote_peer_configuration({"remotePeers": [entry, sibling]})
    assert [declaration.name for declaration in configuration.declarations] == ["Other"]
    (rejection,) = configuration.rejected_entry_reasons
    assert rejection.startswith("remotePeers[0]: ")
    assert reason in rejection


def test_a_duplicate_name_keeps_the_first_declaration():
    configuration = parse_remote_peer_configuration(
        {"remotePeers": [webhook_entry(), webhook_entry(description="second")]}
    )
    assert [declaration.description for declaration in configuration.declarations] == [
        "Grok bot"
    ]
    assert "duplicate" in configuration.rejected_entry_reasons[0]


@pytest.mark.parametrize("document", [[], "x", {"remotePeers": {}}])
def test_a_malformed_document_raises_instead_of_yielding_an_empty_fleet(document):
    with pytest.raises(RemotePeerConfigurationError):
        parse_remote_peer_configuration(document)


def test_a_missing_file_means_no_remote_peers_and_has_no_fingerprint(tmp_path):
    missing = tmp_path / "absent.json"
    assert read_remote_peer_configuration(missing).declarations == ()
    assert fingerprint_configuration_file(missing) is None


def test_unreadable_json_raises(tmp_path):
    configuration_path = tmp_path / "peers.json"
    configuration_path.write_text("{not json", encoding="utf-8")
    with pytest.raises(RemotePeerConfigurationError):
        read_remote_peer_configuration(configuration_path)


def test_relinking_the_file_to_new_content_changes_its_fingerprint(tmp_path):
    first_target = tmp_path / "first.json"
    second_target = tmp_path / "second.json"
    first_target.write_text(json.dumps({"remotePeers": []}), encoding="utf-8")
    second_target.write_text(json.dumps({"remotePeers": []}), encoding="utf-8")
    os.utime(first_target, ns=(1, 1))
    os.utime(second_target, ns=(1, 1))
    link = tmp_path / "peers.json"
    link.symlink_to(first_target)
    before = fingerprint_configuration_file(link)
    link.unlink()
    link.symlink_to(second_target)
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
)
def test_every_finite_timeout_within_the_bound_is_kept(timeout):
    assert reply_timeout_of(timeout) == float(timeout)


@given(
    st.sampled_from([math.nan, math.inf, -math.inf, 10**400])
    | st.floats(min_value=MAXIMUM_REPLY_TIMEOUT_SECONDS, exclude_min=True)
    | st.integers(min_value=int(MAXIMUM_REPLY_TIMEOUT_SECONDS) + 1)
)
def test_non_finite_or_unbounded_timeouts_reject_the_entry(timeout):
    assert reply_timeout_of(timeout) is None

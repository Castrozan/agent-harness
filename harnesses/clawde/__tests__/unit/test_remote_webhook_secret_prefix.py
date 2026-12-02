import string

from hypothesis import given
from hypothesis import strategies as st
from remote_peers.configuration import parse_remote_peer_configuration
from remote_peers.webhook_delivery import webhook_request_headers

PRINTABLE_ASCII = st.text(alphabet=string.printable[:-5] + " ", max_size=24)
SECRET_VALUES = st.text(alphabet=string.ascii_letters + string.digits, min_size=1)
UNSAFE_PREFIXES = st.builds(
    lambda head, unsafe, tail: head + unsafe + tail,
    PRINTABLE_ASCII,
    st.sampled_from(["\r", "\n", "\t", "\x00", "\x7f", "é"]),
    PRINTABLE_ASCII,
)


def entry_with_delivery(**delivery_overrides):
    delivery = {
        "type": "webhook",
        "urlFile": "/run/secrets/gardas-a2a-webhook-url",
        "secretFile": "/run/secrets/gardas-a2a-webhook-secret",
        "secretHeader": "Authorization",
    } | delivery_overrides
    return {"name": "Gardas", "delivery": delivery}


def parse_single_entry(entry):
    return parse_remote_peer_configuration({"remotePeers": [entry]})


def test_the_prefix_defaults_to_empty_so_existing_entries_keep_their_header():
    (declaration,) = parse_single_entry(entry_with_delivery()).declarations
    assert declaration.delivery.secret_prefix == ""


@given(prefix=PRINTABLE_ASCII, secret=SECRET_VALUES)
def test_the_header_carries_the_prefix_followed_by_the_raw_secret(
    tmp_path_factory, prefix, secret
):
    secret_file = tmp_path_factory.mktemp("secret") / "gardas-a2a-webhook-secret"
    secret_file.write_text(f"{secret}\n", encoding="utf-8")
    (declaration,) = parse_single_entry(
        entry_with_delivery(secretFile=str(secret_file), secretPrefix=prefix)
    ).declarations
    headers = webhook_request_headers(declaration.delivery)
    assert headers["Authorization"] == f"{prefix}{secret}"


@given(prefix=UNSAFE_PREFIXES)
def test_an_unsafe_prefix_rejects_the_entry_without_echoing_it(prefix):
    configuration = parse_single_entry(entry_with_delivery(secretPrefix=prefix))
    assert configuration.declarations == ()
    (reason,) = configuration.rejected_entry_reasons
    assert "secretPrefix" in reason
    assert prefix not in reason


def test_a_prefix_without_a_secret_file_is_rejected():
    configuration = parse_single_entry(
        entry_with_delivery(secretFile=None, secretPrefix="Bearer ")
    )
    assert configuration.declarations == ()
    (reason,) = configuration.rejected_entry_reasons
    assert "secretPrefix needs delivery.secretFile" in reason
    assert "Bearer" not in reason

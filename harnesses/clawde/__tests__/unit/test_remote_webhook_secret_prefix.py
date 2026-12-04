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


@given(prefix=PRINTABLE_ASCII | UNSAFE_PREFIXES, secret=SECRET_VALUES)
def test_a_safe_prefix_precedes_the_raw_secret_and_an_unsafe_one_rejects_the_entry(
    tmp_path_factory, prefix, secret
):
    secret_file = tmp_path_factory.mktemp("secret") / "gardas-a2a-webhook-secret"
    secret_file.write_text(f"{secret}\n", encoding="utf-8")
    configuration = parse_remote_peer_configuration(
        {
            "remotePeers": [
                entry_with_delivery(secretFile=str(secret_file), secretPrefix=prefix)
            ]
        }
    )
    if prefix.isprintable() and prefix.isascii():
        (declaration,) = configuration.declarations
        headers = webhook_request_headers(declaration.delivery)
        assert headers["Authorization"] == f"{prefix}{secret}"
        return
    assert configuration.declarations == ()
    (reason,) = configuration.rejected_entry_reasons
    assert "secretPrefix" in reason
    assert prefix not in reason

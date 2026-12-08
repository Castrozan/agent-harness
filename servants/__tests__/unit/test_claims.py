import json
import os

from hypothesis import given
from hypothesis import strategies as st

import catalog
import claims

SERVANT_NAMES = [f"servant-{number}" for number in range(6)]
OWN_NAMES = set(SERVANT_NAMES[:2])
SECONDS_BETWEEN_ARRIVALS = st.sampled_from(
    [0, claims.CLAIM_RETENTION_SECONDS // 2, claims.CLAIM_RETENTION_SECONDS + 1]
)
ARRIVALS = st.lists(
    st.tuples(st.integers(0, len(SERVANT_NAMES) - 1), SECONDS_BETWEEN_ARRIVALS),
    max_size=40,
)


def _names_of_sessions_still_seen(recorded, now):
    return {
        session: claim["name"]
        for session, claim in recorded.items()
        if now - claim["seen"] <= claims.CLAIM_RETENTION_SECONDS
    }


@given(ARRIVALS)
def test_a_name_stays_with_one_session_for_as_long_as_that_session_is_seen(arrivals):
    recorded, now = {}, 0
    for session_number, seconds_elapsed in arrivals:
        now += seconds_elapsed
        names_before = _names_of_sessions_still_seen(recorded, now)
        preferred_names = (
            SERVANT_NAMES[session_number:] + SERVANT_NAMES[:session_number]
        )
        recorded = claims.settled_claims(
            recorded, f"session-{session_number}", preferred_names, OWN_NAMES, now
        )
        names_after = _names_of_sessions_still_seen(recorded, now)
        assert names_before.items() <= names_after.items()
        assert len(set(names_after.values())) == len(names_after)


def _declare_machine(tmp_path, monkeypatch, machine):
    fleet_declaration = tmp_path / machine / "configuration/servants/fleet.json"
    fleet_declaration.parent.mkdir(parents=True)
    fleet_declaration.write_text(
        json.dumps({"machine": machine, "machines": ["chise", "kira", "rin"]})
    )
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / machine / "configuration"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / machine / "state"))


def test_machines_of_one_fleet_never_name_two_sessions_alike(tmp_path, monkeypatch):
    names_by_machine = {}
    for machine in ("chise", "kira", "rin"):
        _declare_machine(tmp_path, monkeypatch, machine)
        names_by_machine[machine] = [
            catalog.select_servant_for_session(f"{machine}-session-{number}")["name"]
            for number in range(25)
        ]
    every_name = sum(names_by_machine.values(), [])
    assert len(set(every_name)) == len(every_name)


def test_a_state_directory_refusing_writes_still_names_the_session(tmp_path):
    state_home = tmp_path / "state"
    state_home.mkdir()
    os.chmod(state_home, 0o500)
    try:
        first = catalog.select_servant_for_session("sandboxed-session")["name"]
        again = catalog.select_servant_for_session("sandboxed-session")["name"]
    finally:
        os.chmod(state_home, 0o700)
    assert first == again
    assert not (state_home / "servants").exists()

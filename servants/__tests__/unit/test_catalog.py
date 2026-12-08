import pytest

import catalog


class TestServantRoster:
    def test_every_entry_carries_a_name_and_a_personality(self):
        for entry in catalog.SERVANT_CATALOG:
            assert entry["name"].strip()
            assert entry["personality"].strip()

    def test_an_entry_carries_nothing_else(self):
        for entry in catalog.SERVANT_CATALOG:
            assert set(entry) == {"name", "personality"}

    def test_names_are_unique(self):
        names = [entry["name"] for entry in catalog.SERVANT_CATALOG]
        assert len(names) == len(set(names))

    def test_the_roster_is_large_enough_that_collisions_are_uncommon(self):
        assert len(catalog.SERVANT_CATALOG) > 90


class TestRosterParsing:
    def test_a_duplicate_name_would_fail_the_catalog_assertion(self):
        parsed = catalog._servants_from_roster("A | one.\nA | two.")
        assert len({entry["name"] for entry in parsed}) < len(parsed)


ACCENTED_SERVANT_NAMES = [
    "Elizabeth Báthory",
    "Hijikata Toshizō",
    "Ibaraki-dōji",
    "Ibuki-dōji",
    "Ryōgi Shiki",
    "Sakamoto Ryōma",
    "Scáthach",
    "Shuten-dōji",
]


@pytest.mark.parametrize("accented_name", ACCENTED_SERVANT_NAMES)
def test_an_accented_name_is_never_flattened_to_ascii(accented_name):
    names = {entry["name"] for entry in catalog.SERVANT_CATALOG}
    assert accented_name in names

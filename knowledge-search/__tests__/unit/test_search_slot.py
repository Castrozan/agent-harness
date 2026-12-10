import fcntl
import queue
import threading

import pytest
from search_slot import acquire_search_slot

SLOT_COUNT = 2


def held_slot(directory, number):
    slot = open(directory / f"notes.slot-{number}.lock", "w")
    fcntl.flock(slot, fcntl.LOCK_EX)
    return slot


@pytest.mark.parametrize("freed_number", range(SLOT_COUNT))
def test_a_waiting_search_takes_whichever_slot_frees_first(tmp_path, freed_number):
    held = [held_slot(tmp_path, number) for number in range(SLOT_COUNT)]
    taken = queue.SimpleQueue()
    waiting = threading.Thread(
        target=lambda: taken.put(acquire_search_slot(tmp_path, "notes", SLOT_COUNT)),
        daemon=True,
    )
    waiting.start()

    held[freed_number].close()
    slot = taken.get(timeout=30)

    assert slot.name == str(tmp_path / f"notes.slot-{freed_number}.lock")
    with open(slot.name, "w") as contender, pytest.raises(BlockingIOError):
        fcntl.flock(contender, fcntl.LOCK_EX | fcntl.LOCK_NB)
    slot.close()
    held[1 - freed_number].close()
    acquire_search_slot(tmp_path, "notes", SLOT_COUNT).close()

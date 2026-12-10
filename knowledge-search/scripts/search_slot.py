import fcntl
import queue
import threading


class SlotRace:
    def __init__(self):
        self.claims = queue.SimpleQueue()
        self.deciding = threading.Lock()
        self.claimed = False

    def contend(self, slot):
        fcntl.flock(slot, fcntl.LOCK_EX)
        with self.deciding:
            lost = self.claimed
            self.claimed = True
        if lost:
            slot.close()
            return
        self.claims.put(slot)


def acquire_search_slot(directory, index_name, slot_count):
    race = SlotRace()
    for number in range(slot_count):
        slot = open(directory / f"{index_name}.slot-{number}.lock", "w")
        threading.Thread(target=race.contend, args=(slot,), daemon=True).start()
    return race.claims.get()

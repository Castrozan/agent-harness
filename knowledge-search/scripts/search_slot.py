import fcntl
import queue
import threading


class SlotRace:
    def __init__(self):
        self.claims = queue.SimpleQueue()
        self.deciding = threading.Lock()
        self.claimed = False

    def contend(self, slot_path):
        slot = open(slot_path, "w")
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
        slot_path = directory / f"{index_name}.slot-{number}.lock"
        threading.Thread(target=race.contend, args=(slot_path,), daemon=True).start()
    return race.claims.get()

import json
import subprocess
import threading

RECONNECT_DELAY_SECONDS = 5.0


class RexEventStream:
    def __init__(self, on_event, on_connection_change) -> None:
        self._on_event = on_event
        self._on_connection_change = on_connection_change
        self._should_stop = threading.Event()

    def start(self) -> None:
        threading.Thread(target=self._follow_until_stopped, daemon=True).start()

    def stop(self) -> None:
        self._should_stop.set()

    def _follow_until_stopped(self) -> None:
        while not self._should_stop.is_set():
            self._follow_one_connection()
            self._should_stop.wait(RECONNECT_DELAY_SECONDS)

    def _follow_one_connection(self) -> None:
        try:
            process = subprocess.Popen(
                ["rex", "--autostart=false", "events", "--all", "--json"],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
            )
        except OSError:
            return
        self._on_connection_change()
        for line in process.stdout:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict):
                self._on_event(event)
        process.wait()
        self._on_connection_change()

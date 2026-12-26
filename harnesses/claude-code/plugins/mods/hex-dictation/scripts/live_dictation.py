import array
import contextlib
import json
import os
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

SAMPLES_PER_SECOND = 16000
BYTES_PER_SAMPLE = 2
BYTES_PER_SECOND = SAMPLES_PER_SECOND * BYTES_PER_SAMPLE
NEW_AUDIO_WORTH_TRANSCRIBING = BYTES_PER_SECOND // 4
LARGEST_SHARE_OF_TIME_TRANSCRIBING = 0.25
LONGEST_REVISED_AUDIO = 20 * BYTES_PER_SECOND
SHORTEST_SETTLED_AUDIO = 8 * BYTES_PER_SECOND
PAUSE_SEARCH_STEP = BYTES_PER_SECOND // 5
REQUEST_TIMEOUT_SECONDS = 15
LARGEST_AUDIO_REQUEST = 256 * 1024
MOMENTARY_REFUSALS = (409, 429, 503)
LONGEST_WAIT_FOR_HEX_SECONDS = 30
HEX_RETRY_SECONDS = 0.1


class DictationFailure(Exception):
    pass


class HexUnavailable(DictationFailure):
    pass


class Hex:
    def __init__(self):
        try:
            with open(discovery_file()) as discovery:
                endpoint = json.load(discovery)
        except OSError as failure:
            raise DictationFailure("Hex is not running") from failure
        self.address = f"http://127.0.0.1:{endpoint['port']}"
        self.token = endpoint["token"]

    def post(self, path, body, content_type="application/json", stream_token=""):
        request = urllib.request.Request(
            self.address + path,
            data=body,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": content_type,
                "X-Hex-Stream-Token": stream_token,
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as reply:
                return json.loads(reply.read() or b"{}")
        except urllib.error.HTTPError as failure:
            refusal = failure.read().decode() or str(failure)
            if failure.code in MOMENTARY_REFUSALS:
                raise HexUnavailable(refusal) from failure
            raise DictationFailure(refusal) from failure
        except OSError as failure:
            raise HexUnavailable("Hex is not answering") from failure

    def transcribe(self, audio):
        audio_format = {"sampleFormat": "s16le", "sampleRate": SAMPLES_PER_SECOND}
        stream = self.post("/streams", json.dumps(audio_format).encode())
        path, stream_token = f"/streams/{stream['id']}", stream["ownerToken"]
        try:
            for start in range(0, len(audio), LARGEST_AUDIO_REQUEST):
                piece = audio[start : start + LARGEST_AUDIO_REQUEST]
                self.post(f"{path}/audio", piece, "application/octet-stream", stream_token)
            reply = self.post(f"{path}/finish?process=global", b"", stream_token=stream_token)
        except DictationFailure:
            self.abandon(path, stream_token)
            raise
        return reply["processed"].strip()

    def abandon(self, path, stream_token):
        with contextlib.suppress(DictationFailure):
            self.post(f"{path}/cancel", b"", stream_token=stream_token)

    def transcribe_when_free(self, audio):
        deadline = time.monotonic() + LONGEST_WAIT_FOR_HEX_SECONDS
        while True:
            try:
                return self.transcribe(audio)
            except HexUnavailable:
                if time.monotonic() > deadline:
                    raise
                time.sleep(HEX_RETRY_SECONDS)


def discovery_file():
    if sys.platform == "darwin":
        data_directory = os.path.expanduser("~/Library/Application Support")
    else:
        data_directory = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(data_directory, "hex", "local-api.json")


def microphone_input():
    if sys.platform == "darwin":
        return ["-f", "avfoundation", "-i", ":default"]
    return ["-f", "pulse", "-fragment_size", str(BYTES_PER_SECOND // 20), "-i", "default"]


class Microphone:
    def __init__(self, ffmpeg):
        self.audio = bytearray()
        self.ended = False
        self.stopped = False
        self.changed = threading.Condition()
        self.recorder = subprocess.Popen(
            [ffmpeg, "-nostdin", "-v", "error", *microphone_input()]
            + ["-ar", str(SAMPLES_PER_SECOND), "-ac", "1", "-f", "s16le", "-flush_packets", "1", "-"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            bufsize=0,
        )
        threading.Thread(target=self.collect, daemon=True).start()

    def collect(self):
        while piece := self.recorder.stdout.read(BYTES_PER_SECOND):
            with self.changed:
                self.audio += piece
                self.changed.notify()
        with self.changed:
            self.ended = True
            self.changed.notify()

    def stop(self):
        self.stopped = True
        self.recorder.terminate()

    def wait_for_audio_beyond(self, length):
        with self.changed:
            self.changed.wait_for(lambda: self.ended or len(self.audio) >= length)
            whole_samples = len(self.audio) // BYTES_PER_SAMPLE * BYTES_PER_SAMPLE
            return bytes(self.audio[:whole_samples]), self.ended


def loudness(audio):
    return sum(sample * sample for sample in array.array("h", audio))


def quietest_moment(audio):
    starts = range(SHORTEST_SETTLED_AUDIO, LONGEST_REVISED_AUDIO - PAUSE_SEARCH_STEP, PAUSE_SEARCH_STEP)
    quietest = min(starts, key=lambda start: loudness(audio[start : start + PAUSE_SEARCH_STEP]))
    return quietest + PAUSE_SEARCH_STEP // 2


def dictate(microphone, hex_app, report):
    settled_text = []
    settled_length = 0
    heard_length = 0
    ended = False
    transcribing_seconds = 0
    while not ended:
        seconds_between_passes = transcribing_seconds / LARGEST_SHARE_OF_TIME_TRANSCRIBING
        new_audio = max(NEW_AUDIO_WORTH_TRANSCRIBING, int(seconds_between_passes * BYTES_PER_SECOND))
        audio, ended = microphone.wait_for_audio_beyond(heard_length + new_audio)
        heard_length = len(audio)
        transcribing_started = time.monotonic()
        if heard_length == 0 and not microphone.stopped:
            raise DictationFailure("the microphone gave no audio")
        while heard_length - settled_length > LONGEST_REVISED_AUDIO:
            unsettled = audio[settled_length:]
            pause = quietest_moment(unsettled)
            settled_text.append(hex_app.transcribe_when_free(unsettled[:pause]))
            settled_length += pause
        unsettled = audio[settled_length:]
        try:
            latest_text = ""
            if unsettled:
                latest_text = hex_app.transcribe_when_free(unsettled) if ended else hex_app.transcribe(unsettled)
        except HexUnavailable:
            if ended:
                raise
            continue
        transcribing_seconds = time.monotonic() - transcribing_started
        text = " ".join(filter(None, [*settled_text, latest_text]))
        report({"text": text, "final": ended})


def report(message):
    print(json.dumps(message), flush=True)


def stop_when_input_closes(microphone):
    while os.read(sys.stdin.fileno(), 1024):
        pass
    microphone.stop()


def main():
    microphone = Microphone(sys.argv[1])
    threading.Thread(target=stop_when_input_closes, args=(microphone,), daemon=True).start()
    try:
        dictate(microphone, Hex(), report)
    except DictationFailure as failure:
        report({"failure": str(failure)})
    finally:
        microphone.stop()


if __name__ == "__main__":
    main()

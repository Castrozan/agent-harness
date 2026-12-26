import array
import json
import os
import subprocess
import sys
import threading
import time

from hex_client import DictationFailure, Hex, HexUnavailable

SAMPLES_PER_SECOND = 16000
BYTES_PER_SAMPLE = 2
BYTES_PER_SECOND = SAMPLES_PER_SECOND * BYTES_PER_SAMPLE
NEW_AUDIO_WORTH_TRANSCRIBING = BYTES_PER_SECOND // 4
LARGEST_SHARE_OF_TIME_TRANSCRIBING = 0.25
LONGEST_REST_SECONDS = 2
LONGEST_REVISED_AUDIO = 20 * BYTES_PER_SECOND
SHORTEST_SETTLED_AUDIO = 8 * BYTES_PER_SECOND
PAUSE_SEARCH_STEP = BYTES_PER_SECOND // 5


def sox_recording(sox):
    raw_speech = [
        "-t",
        "raw",
        "-r",
        str(SAMPLES_PER_SECOND),
        "-c",
        "1",
        "-e",
        "signed",
        "-b",
        "16",
        "-L",
        "-",
    ]
    return [sox, "-V1", "-q", "-t", "coreaudio", "default", *raw_speech]


def ffmpeg_recording(ffmpeg):
    microphone = [
        "-f",
        "pulse",
        "-fragment_size",
        str(BYTES_PER_SECOND // 20),
        "-i",
        "default",
    ]
    raw_speech = [
        "-ar",
        str(SAMPLES_PER_SECOND),
        "-ac",
        "1",
        "-f",
        "s16le",
        "-flush_packets",
        "1",
        "-",
    ]
    return [ffmpeg, "-nostdin", "-v", "error", *microphone, *raw_speech]


def recording_command(recorder):
    return (
        sox_recording(recorder)
        if sys.platform == "darwin"
        else ffmpeg_recording(recorder)
    )


class Microphone:
    def __init__(self, recorder):
        self.audio = bytearray()
        self.ended = False
        self.stopped = False
        self.changed = threading.Condition()
        self.recorder = subprocess.Popen(
            [ffmpeg, "-nostdin", "-v", "error", *microphone_input()]
            + [
                "-ar",
                str(SAMPLES_PER_SECOND),
                "-ac",
                "1",
                "-f",
                "s16le",
                "-flush_packets",
                "1",
                "-",
            ],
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
            if whole_samples == 0 and not self.stopped:
                raise DictationFailure("the microphone gave no audio")
            return bytes(self.audio[:whole_samples]), self.ended


def loudness(audio):
    return sum(sample * sample for sample in array.array("h", audio))


def quietest_moment(audio):
    starts = range(
        SHORTEST_SETTLED_AUDIO,
        LONGEST_REVISED_AUDIO - PAUSE_SEARCH_STEP,
        PAUSE_SEARCH_STEP,
    )
    quietest = min(
        starts, key=lambda start: loudness(audio[start : start + PAUSE_SEARCH_STEP])
    )
    return quietest + PAUSE_SEARCH_STEP // 2


class LiveTranscript:
    def __init__(self, hex_app):
        self.hex_app = hex_app
        self.settled_text = []
        self.settled_length = 0

    def settle_oldest(self, audio):
        while len(audio) - self.settled_length > LONGEST_REVISED_AUDIO:
            unsettled = audio[self.settled_length :]
            pause = quietest_moment(unsettled)
            self.settled_text.append(
                self.hex_app.transcribe_when_free(unsettled[:pause])
            )
            self.settled_length += pause

    def text_of(self, audio, ended):
        self.settle_oldest(audio)
        unsettled = audio[self.settled_length :]
        transcribe = (
            self.hex_app.transcribe_when_free if ended else self.hex_app.transcribe
        )
        latest_text = transcribe(unsettled) if unsettled else ""
        return " ".join(filter(None, [*self.settled_text, latest_text]))


def audio_until_next_pass(transcribing_seconds):
    seconds_between_passes = min(
        transcribing_seconds / LARGEST_SHARE_OF_TIME_TRANSCRIBING,
        transcribing_seconds + LONGEST_REST_SECONDS,
    )
    return max(
        NEW_AUDIO_WORTH_TRANSCRIBING, int(seconds_between_passes * BYTES_PER_SECOND)
    )


def dictate(microphone, hex_app, report):
    transcript = LiveTranscript(hex_app)
    heard_length = 0
    ended = False
    transcribing_seconds = 0
    while not ended:
        audio, ended = microphone.wait_for_audio_beyond(
            heard_length + audio_until_next_pass(transcribing_seconds)
        )
        heard_length = len(audio)
        transcribing_started = time.monotonic()
        try:
            report({"text": transcript.text_of(audio, ended), "final": ended})
        except HexUnavailable:
            if ended:
                raise
            continue
        transcribing_seconds = time.monotonic() - transcribing_started


def report(message):
    print(json.dumps(message), flush=True)


def stop_when_input_closes(microphone):
    while os.read(sys.stdin.fileno(), 1024):
        pass
    microphone.stop()


def main():
    microphone = Microphone(sys.argv[1])
    threading.Thread(
        target=stop_when_input_closes, args=(microphone,), daemon=True
    ).start()
    try:
        dictate(microphone, Hex(SAMPLES_PER_SECOND), report)
    except DictationFailure as failure:
        report({"failure": str(failure)})
    finally:
        microphone.stop()


if __name__ == "__main__":
    main()

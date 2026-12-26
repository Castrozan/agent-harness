import subprocess
import sys
import threading

from hex_client import DictationFailure

SAMPLES_PER_SECOND = 16000
BYTES_PER_SAMPLE = 2
BYTES_PER_SECOND = SAMPLES_PER_SECOND * BYTES_PER_SAMPLE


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
            recording_command(recorder),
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

import contextlib
import http.client
import json
import os
import sys
import time

REQUEST_TIMEOUT_SECONDS = 15
LARGEST_AUDIO_REQUEST = 256 * 1024
MOMENTARY_REFUSALS = (409, 429, 503)
LONGEST_WAIT_FOR_HEX_SECONDS = 30
HEX_RETRY_SECONDS = 0.1


class DictationFailure(Exception):
    pass


class HexUnavailable(DictationFailure):
    pass


def discovery_file():
    if sys.platform == "darwin":
        data_directory = os.path.expanduser("~/Library/Application Support")
    else:
        data_directory = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(data_directory, "hex", "local-api.json")


def accepted_reply(status, content):
    if status in MOMENTARY_REFUSALS:
        raise HexUnavailable(content.decode())
    if status >= 400:
        raise DictationFailure(content.decode() or f"Hex answered {status}")
    return json.loads(content or b"{}")


class Hex:
    def __init__(self, samples_per_second):
        try:
            with open(discovery_file()) as discovery:
                endpoint = json.load(discovery)
        except OSError as failure:
            raise DictationFailure("Hex is not running") from failure
        self.port = endpoint["port"]
        self.token = endpoint["token"]
        self.audio_format = {"sampleFormat": "s16le", "sampleRate": samples_per_second}

    def post(self, path, body, content_type="application/json", stream_token=""):
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": content_type,
            "X-Hex-Stream-Token": stream_token,
        }
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=REQUEST_TIMEOUT_SECONDS)
        try:
            connection.request("POST", path, body, headers)
            reply = connection.getresponse()
            content = reply.read()
        except (OSError, http.client.HTTPException) as failure:
            raise HexUnavailable("Hex is not answering") from failure
        finally:
            connection.close()
        return accepted_reply(reply.status, content)

    def transcribe(self, audio):
        stream = self.post("/streams", json.dumps(self.audio_format).encode())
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

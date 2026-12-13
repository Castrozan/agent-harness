import os
import subprocess
import tempfile
from pathlib import Path

from twikit_cli_authentication import get_client
from twikit_cli_serializers import output_json

FFMPEG_BINARY_VARIABLE = "TWIKIT_FFMPEG_BINARY"
WHISPER_BINARY_VARIABLE = "TWIKIT_WHISPER_BINARY"
WHISPER_MODEL_VARIABLE = "TWIKIT_WHISPER_MODEL"
DEFAULT_WHISPER_MODEL = "~/.cache/whisper-cpp/models/ggml-base.en.bin"
AUDIO_TOOL_TIMEOUT_SECONDS = 900


class SpaceAudioError(Exception):
    pass


def serialize_space(space):
    return {
        "id": space.id,
        "title": space.title,
        "state": space.state,
        "replay_available": space.is_available_for_replay,
        "started_at": space.started_at,
        "url": f"https://x.com/i/spaces/{space.id}",
    }


def whisper_model_path():
    model = Path(
        os.environ.get(WHISPER_MODEL_VARIABLE, DEFAULT_WHISPER_MODEL)
    ).expanduser()
    if not model.is_file():
        raise SpaceAudioError(f"Whisper model missing at {model}")
    return model


def run_audio_tool(command):
    completed = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=AUDIO_TOOL_TIMEOUT_SECONDS,
        check=False,
    )
    if completed.returncode != 0:
        raise SpaceAudioError(
            f"{Path(command[0]).name} failed: {completed.stderr.strip()[-300:]}"
        )
    return completed.stdout


def transcribe_stream(stream_url, start_seconds, duration_seconds):
    model = whisper_model_path()
    with tempfile.TemporaryDirectory() as working_directory:
        audio_path = str(Path(working_directory) / "space.wav")
        run_audio_tool(
            [
                os.environ.get(FFMPEG_BINARY_VARIABLE, "ffmpeg"),
                "-loglevel",
                "error",
                "-ss",
                str(start_seconds),
                "-t",
                str(duration_seconds),
                "-i",
                stream_url,
                "-ar",
                "16000",
                "-ac",
                "1",
                audio_path,
            ]
        )
        transcript = run_audio_tool(
            [
                os.environ.get(WHISPER_BINARY_VARIABLE, "whisper-cli"),
                "-m",
                str(model),
                "-f",
                audio_path,
                "-nt",
            ]
        )
    return " ".join(transcript.split())


async def fetch_space(client, reference):
    if "/" in reference:
        return await client.spaces.get_space_by_url(reference)
    return await client.spaces.get_space(reference)


async def command_space_search(args):
    client = await get_client()
    try:
        spaces = await client.spaces.search(args.query)
        output_json([serialize_space(space) for space in spaces][: args.count])
    except Exception as error:
        output_json(
            {
                "error": f"Space search failed for '{args.query}': {error}",
                "query": args.query,
            }
        )


async def command_space(args):
    client = await get_client()
    try:
        space = await fetch_space(client, args.space)
        output_json(
            {
                **serialize_space(space),
                "stream_url": await client.spaces.stream_url(space),
            }
        )
    except Exception as error:
        output_json(
            {"error": f"Space {args.space} failed: {error}", "space": args.space}
        )


async def command_space_transcript(args):
    client = await get_client()
    try:
        space = await fetch_space(client, args.space)
        stream_url = await client.spaces.stream_url(space)
        if not stream_url:
            raise SpaceAudioError("the Space has no live stream or replay")
        output_json(
            {
                **serialize_space(space),
                "start_seconds": args.start,
                "duration_seconds": args.seconds,
                "transcript": transcribe_stream(stream_url, args.start, args.seconds),
            }
        )
    except Exception as error:
        output_json(
            {
                "error": f"Space transcript failed for {args.space}: {error}",
                "space": args.space,
            }
        )


def register_subcommands(subparsers):
    search_parser = subparsers.add_parser("space-search", help="Search live Spaces")
    search_parser.add_argument("query", help="Search query")
    search_parser.add_argument("-n", "--count", type=int, default=10)
    space_parser = subparsers.add_parser("space", help="Space details and stream")
    space_parser.add_argument("space", help="Space ID or URL")
    transcript_parser = subparsers.add_parser(
        "space-transcript", help="Transcribe a slice of a live or replayable Space"
    )
    transcript_parser.add_argument("space", help="Space ID or URL")
    transcript_parser.add_argument("--start", type=int, default=0)
    transcript_parser.add_argument("--seconds", type=int, default=600)


COMMAND_HANDLERS = {
    "space-search": command_space_search,
    "space": command_space,
    "space-transcript": command_space_transcript,
}

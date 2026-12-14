import json
import sys
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock


class ResultPage(list):
    def __init__(self, posts, following_page=None):
        super().__init__(posts)
        self.following_page = following_page

    async def next(self):
        return self.following_page


def test_keyword_trend_counts_each_whole_day_oldest_first(
    twitter_modules, twitter_tweet, monkeypatch, capsys
):
    monkeypatch.setattr(
        twitter_modules.trend_operations, "current_utc_date", lambda: date(2026, 3, 3)
    )
    pause = AsyncMock()
    monkeypatch.setattr(twitter_modules.trend_operations.asyncio, "sleep", pause)
    quiet = SimpleNamespace(
        **{**vars(twitter_tweet), "favorite_count": None, "view_count": "n/a"}
    )
    loud = SimpleNamespace(
        **{**vars(twitter_tweet), "id": "loud", "favorite_count": 9, "view_count": "40"}
    )
    twitter_modules.client.search_tweet.side_effect = [
        ResultPage([quiet], ResultPage([loud, quiet], ResultPage([]))),
        ResultPage([]),
    ]
    monkeypatch.setattr(
        sys,
        "argv",
        ["twikit-cli", "keyword-trend", "nix", "--days", "2", "--per-day-limit", "2"],
    )
    twitter_modules.cli.main()
    assert [call.args for call in pause.await_args_list] == [(2,)] * 3
    assert [
        call.args for call in twitter_modules.client.search_tweet.await_args_list
    ] == [
        ("nix since_time:1772323200 until_time:1772409600", "Latest"),
        ("nix since_time:1772409600 until_time:1772496000", "Latest"),
    ]
    assert json.loads(capsys.readouterr().out) == {
        "term": "nix",
        "per_day_limit": 2,
        "days": [
            {
                "date": "2026-03-01",
                "posts": 2,
                "capped": True,
                "likes": 9,
                "views": 40,
                "top_post_url": "https://x.com/reader/status/loud",
            },
            {
                "date": "2026-03-02",
                "posts": 0,
                "capped": False,
                "likes": 0,
                "views": 0,
                "top_post_url": None,
            },
        ],
    }


def test_space_transcript_cuts_the_requested_slice_and_reports_tool_failures(
    twitter_modules, tmp_path, monkeypatch, capsys
):
    space_operations = twitter_modules.space_operations
    model = tmp_path / "model.bin"
    model.write_text("weights")
    monkeypatch.setenv(space_operations.WHISPER_MODEL_VARIABLE, str(model))
    space = SimpleNamespace(
        id="space-1",
        title="Agents",
        state="Ended",
        is_available_for_replay=True,
        started_at=5,
    )
    spaces = SimpleNamespace(
        get_space_by_url=AsyncMock(return_value=space),
        stream_url=AsyncMock(return_value="https://stream/playlist.m3u8"),
    )
    twitter_modules.client.spaces = spaces
    commands = []

    def run(command, **options):
        commands.append(command)
        failed = command[0] == "whisper-cli" and len(commands) > 2
        return SimpleNamespace(
            returncode=int(failed), stdout=" hello\n  world \n", stderr="bad model"
        )

    monkeypatch.setattr(space_operations.subprocess, "run", run)

    def transcript():
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "twikit-cli",
                "space-transcript",
                "https://x.com/i/spaces/space-1",
                "--start",
                "900",
                "--seconds",
                "45",
            ],
        )
        twitter_modules.cli.main()
        return json.loads(capsys.readouterr().out)

    assert transcript() == {
        "id": "space-1",
        "title": "Agents",
        "state": "Ended",
        "replay_available": True,
        "started_at": 5,
        "url": "https://x.com/i/spaces/space-1",
        "start_seconds": 900,
        "duration_seconds": 45,
        "transcript": "hello world",
    }
    ffmpeg_command = commands[0]
    assert ffmpeg_command[ffmpeg_command.index("-ss") + 1] == "900"
    assert ffmpeg_command[ffmpeg_command.index("-t") + 1] == "45"
    assert "https://stream/playlist.m3u8" in ffmpeg_command
    assert "whisper-cli failed: bad model" in transcript()["error"]
    spaces.stream_url.return_value = None
    assert "no live stream or replay" in transcript()["error"]

import json
import sys
from datetime import date, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock


def build_bookmark(twitter_tweet, identifier, name="Reader"):
    user = SimpleNamespace(**{**vars(twitter_tweet.user), "name": name})
    return SimpleNamespace(
        **{
            **vars(twitter_tweet),
            "id": identifier,
            "text": "café\nsecond",
            "user": user,
        }
    )


def test_each_bookmark_reaches_the_inbox_exactly_once(
    twitter_modules, twitter_tweet, tmp_path, monkeypatch, capsys
):
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    ledger = tmp_path / "state" / "sent.txt"
    monkeypatch.setenv("TWIKIT_READING_INBOX_LEDGER", str(ledger))
    monkeypatch.setattr(
        twitter_modules.inbox_operations,
        "current_local_time",
        lambda: datetime(2026, 3, 2, 9, 5, 7),
    )
    (inbox / "older.md").write_text("see https://x.com/other/status/1234 here")
    twitter_modules.client.get_bookmarks.return_value = [
        build_bookmark(twitter_tweet, "1234"),
        build_bookmark(twitter_tweet, "123"),
        build_bookmark(twitter_tweet, "123"),
        build_bookmark(twitter_tweet, "77", name="A/B"),
        build_bookmark(twitter_tweet, "78", name="A/B"),
    ]

    def sweep(directory):
        monkeypatch.setattr(
            sys,
            "argv",
            ["twikit-cli", "bookmarks-to-inbox", "-n", "5", "--inbox", str(directory)],
        )
        twitter_modules.cli.main()
        return json.loads(capsys.readouterr().out)

    first = sweep(inbox)
    twitter_modules.client.get_bookmarks.assert_awaited_once_with(count=5)
    assert first == {
        "written": [
            "Tweet from Reader (2026-03-02 09-05-07).md",
            "Tweet from A B (2026-03-02 09-05-07).md",
            "Tweet from A B (2026-03-02 09-05-07) 2.md",
        ],
        "skipped": 2,
        "inbox": str(inbox),
    }
    assert (inbox / first["written"][0]).read_text() == (
        "[[ReadItLater]] [[Tweet]]\n\n"
        "# [Reader](https://x.com/reader/status/123)\n\n"
        "> café\n> second\n> \n"
        "> — Reader (@reader) [today](https://x.com/reader/status/123)\n"
    )
    for note in first["written"]:
        (inbox / note).unlink()
    assert sweep(inbox) == {"written": [], "skipped": 5, "inbox": str(inbox)}
    assert ledger.read_text().split() == ["123", "77", "78"]
    missing = tmp_path / "absent"
    assert "error" in sweep(missing)
    assert not missing.exists()


def test_keyword_trend_counts_each_whole_day_oldest_first(
    twitter_modules, twitter_tweet, monkeypatch, capsys
):
    monkeypatch.setattr(
        twitter_modules.trend_operations, "current_utc_date", lambda: date(2026, 3, 3)
    )
    quiet = SimpleNamespace(
        **{**vars(twitter_tweet), "favorite_count": None, "view_count": "n/a"}
    )
    loud = SimpleNamespace(
        **{**vars(twitter_tweet), "id": "loud", "favorite_count": 9, "view_count": "40"}
    )
    twitter_modules.client.search_tweet.side_effect = [[quiet, loud], []]
    monkeypatch.setattr(
        sys,
        "argv",
        ["twikit-cli", "keyword-trend", "nix", "--days", "2", "--per-day-limit", "2"],
    )
    twitter_modules.cli.main()
    assert [
        call.args for call in twitter_modules.client.search_tweet.await_args_list
    ] == [
        ("nix since:2026-03-01 until:2026-03-02", "Latest"),
        ("nix since:2026-03-02 until:2026-03-03", "Latest"),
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

import json
import sys
from datetime import date, datetime
from types import SimpleNamespace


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

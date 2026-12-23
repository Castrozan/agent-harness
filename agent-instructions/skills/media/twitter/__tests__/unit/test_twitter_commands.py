import json
import sys
from types import SimpleNamespace

import pytest
from twitter_command_cases import (
    EXPECTED_URL_BY_KIND,
    FAILING_COMMAND_CASES,
    READ_AND_POST_COMMAND_CASES,
)


@pytest.mark.parametrize(
    "arguments,method,positionals,keywords,kind", READ_AND_POST_COMMAND_CASES
)
def test_commands_preserve_cli_arguments_and_json(
    twitter_modules,
    twitter_records,
    monkeypatch,
    capsys,
    arguments,
    method,
    positionals,
    keywords,
    kind,
):
    client = twitter_modules.client
    client.get_user_by_screen_name.return_value = twitter_records["user"]
    getattr(client, method).return_value = twitter_records.get(kind)
    monkeypatch.setattr(sys, "argv", ["twikit-cli", *arguments])
    twitter_modules.cli.main()
    getattr(client, method).assert_awaited_once_with(*positionals, **keywords)
    result = json.loads(capsys.readouterr().out)
    if kind == "trends":
        assert result == [
            {"name": "Nix", "tweets_count": "1K posts", "domain_context": "Tech"}
        ]
        return
    if kind == "membership":
        assert result["list_id"] == "list-1"
        assert result["username"] == "reader"
        return
    item = result[0] if isinstance(result, list) else result
    assert item["url"] == EXPECTED_URL_BY_KIND[kind]
    if kind in {"tweet", "tweets"}:
        assert item["text"] == "café"
        assert item["view_count"] == 10


@pytest.mark.parametrize(
    "command,method,status",
    [
        ("like", "favorite_tweet", "liked"),
        ("retweet", "retweet", "retweeted"),
        ("bookmark", "create_bookmark", "bookmarked"),
        ("dm", "send_dm", "sent"),
        ("community-join", "join_community", "joined"),
    ],
)
def test_write_commands_acknowledge_only_success(
    twitter_modules, monkeypatch, capsys, command, method, status
):
    positionals = ["target", "message"] if command == "dm" else ["target"]
    monkeypatch.setattr(sys, "argv", ["twikit-cli", command, *positionals])
    twitter_modules.cli.main()
    getattr(twitter_modules.client, method).assert_awaited_once_with(*positionals)
    key = {"dm": "user_id", "community-join": "community_id"}.get(command, "tweet_id")
    assert json.loads(capsys.readouterr().out) == {"status": status, key: "target"}
    getattr(twitter_modules.client, method).side_effect = RuntimeError("rejected")
    twitter_modules.cli.main()
    failure = json.loads(capsys.readouterr().out)
    assert "rejected" in failure["error"]
    assert "status" not in failure
    assert failure[key] == "target"


@pytest.mark.parametrize("arguments,method", FAILING_COMMAND_CASES)
def test_read_failures_emit_json_context(
    twitter_modules, monkeypatch, capsys, arguments, method
):
    getattr(twitter_modules.client, method).side_effect = KeyError("unavailable")
    monkeypatch.setattr(sys, "argv", ["twikit-cli", *arguments])
    twitter_modules.cli.main()
    failure = json.loads(capsys.readouterr().out)
    assert "unavailable" in failure["error"]
    if len(arguments) > 1 and arguments[0] != "post":
        assert arguments[1] in failure.values()


def test_retweet_keeps_the_original_author_beside_the_full_text(
    twitter_modules, twitter_tweet
):
    twitter_tweet.full_text = "the whole original post"
    twitter_tweet.retweeted_tweet = SimpleNamespace(
        full_text="the whole original post",
        user=SimpleNamespace(screen_name="author"),
    )
    serialized = twitter_modules.serializers.serialize_tweet(twitter_tweet)
    assert serialized["text"] == "RT @author: the whole original post"
    assert serialized["user"]["username"] == "reader"


def test_replies_apply_limit_and_thread_omits_duplicate_root(
    twitter_modules, twitter_tweet, monkeypatch, capsys
):
    reply = SimpleNamespace(**{**vars(twitter_tweet), "id": "reply", "user": None})
    nested = SimpleNamespace(**{**vars(twitter_tweet), "id": "nested"})
    reply.replies = [nested]
    twitter_tweet.replies = [reply, nested]
    twitter_tweet.thread = [twitter_tweet, reply]
    twitter_modules.client.get_tweet_by_id.return_value = twitter_tweet
    monkeypatch.setattr(sys, "argv", ["twikit-cli", "replies", "tweet-1", "-n", "2"])
    twitter_modules.cli.main()
    result = json.loads(capsys.readouterr().out)
    assert [item["id"] for item in result] == ["reply", "nested"]
    assert result[0]["url"] is None
    assert result[0]["user"]["id"] is None
    monkeypatch.setattr(sys, "argv", ["twikit-cli", "thread", "tweet-1"])
    twitter_modules.cli.main()
    assert [item["id"] for item in json.loads(capsys.readouterr().out)] == [
        "tweet-1",
        "reply",
    ]

import importlib
import importlib.util
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest


@pytest.fixture
def twitter_modules(monkeypatch):
    directory = Path(__file__).resolve().parents[2] / "scripts"
    monkeypatch.syspath_prepend(str(directory))
    modules = {
        name: importlib.import_module(f"twikit_cli_{name}")
        for name in (
            "authentication",
            "serializers",
            "read_operations",
            "write_operations",
            "community_operations",
            "list_operations",
            "trend_operations",
            "space_operations",
        )
    }
    specification = importlib.util.spec_from_file_location(
        "twitter_test_cli", directory / "twikit-cli.py"
    )
    cli = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(cli)
    client = SimpleNamespace()
    for name in (
        "search_tweet",
        "get_user_by_screen_name",
        "get_user_tweets",
        "get_tweet_by_id",
        "get_trends",
        "get_user_followers",
        "get_user_following",
        "get_bookmarks",
        "get_timeline",
        "user",
        "create_tweet",
        "favorite_tweet",
        "retweet",
        "create_bookmark",
        "send_dm",
        "search_community",
        "get_community",
        "get_community_tweets",
        "search_community_tweet",
        "get_community_members",
        "get_communities_timeline",
        "join_community",
        "get_lists",
        "search_list",
        "get_list_tweets",
        "get_list_members",
        "create_list",
        "add_list_member",
        "remove_list_member",
    ):
        setattr(client, name, AsyncMock())
    for name in (
        "read_operations",
        "write_operations",
        "community_operations",
        "list_operations",
        "trend_operations",
        "space_operations",
    ):
        monkeypatch.setattr(modules[name], "get_client", AsyncMock(return_value=client))
    return SimpleNamespace(**modules, cli=cli, client=client)


@pytest.fixture
def twitter_user():
    return SimpleNamespace(
        id="user-1",
        name="Reader",
        screen_name="reader",
        description="Profile",
        followers_count=5,
        following_count=3,
        statuses_count=12,
        verified=False,
        created_at="today",
    )


@pytest.fixture
def twitter_tweet(twitter_user):
    return SimpleNamespace(
        id="tweet-1",
        text="caf",
        full_text="café",
        retweeted_tweet=None,
        created_at="today",
        user=twitter_user,
        favorite_count=2,
        retweet_count=3,
        reply_count=4,
        view_count=10,
        replies=[],
        thread=[],
    )


@pytest.fixture
def twitter_community():
    return SimpleNamespace(
        id="community-1",
        name="Nix Users",
        description="About Nix",
        member_count=42,
        is_member=True,
        role="Member",
        join_policy="Open",
        is_nsfw=False,
    )


@pytest.fixture
def twitter_community_member():
    return SimpleNamespace(id="member-1", name="Member", screen_name="member")


@pytest.fixture
def twitter_list():
    return SimpleNamespace(
        id="list-1",
        name="Nix people",
        description="People",
        member_count=7,
        subscriber_count=9,
        mode="Public",
    )


@pytest.fixture
def twitter_records(
    twitter_user,
    twitter_tweet,
    twitter_community,
    twitter_community_member,
    twitter_list,
):
    return {
        "tweets": [
            twitter_tweet,
            SimpleNamespace(
                **{**vars(twitter_tweet), "retweeted_tweet": twitter_tweet}
            ),
        ],
        "tweet": twitter_tweet,
        "users": [twitter_user],
        "user": twitter_user,
        "communities": [twitter_community],
        "community": twitter_community,
        "members": [twitter_community_member],
        "lists": [twitter_list],
        "list": twitter_list,
        "trends": [
            SimpleNamespace(name="Nix", tweets_count="1K posts", domain_context="Tech")
        ],
    }

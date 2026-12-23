import json
import os
from pathlib import Path

COOKIES_PATH = Path(
    os.environ.get(
        "TWIKIT_COOKIES_PATH", str(Path.home() / ".config" / "twikit" / "cookies.json")
    )
)
USERNAME_FILE = os.environ.get("TWIKIT_USERNAME_FILE", "")
EMAIL_FILE = os.environ.get("TWIKIT_EMAIL_FILE", "")
PASSWORD_FILE = os.environ.get("TWIKIT_PASSWORD_FILE", "")


def read_secret_file(filepath):
    if not filepath or not Path(filepath).exists():
        return None
    return Path(filepath).read_text().strip()


def attributed_full_text(tweet):
    original = tweet.retweeted_tweet
    if original and original.user:
        return f"RT @{original.user.screen_name}: {original.full_text}"
    return tweet.full_text


def serialize_tweet(tweet):
    return {
        "id": tweet.id,
        "text": attributed_full_text(tweet),
        "created_at": tweet.created_at,
        "user": {
            "id": tweet.user.id if tweet.user else None,
            "name": tweet.user.name if tweet.user else None,
            "username": tweet.user.screen_name if tweet.user else None,
        },
        "favorite_count": tweet.favorite_count,
        "retweet_count": tweet.retweet_count,
        "reply_count": tweet.reply_count,
        "view_count": tweet.view_count,
        "url": f"https://x.com/{tweet.user.screen_name}/status/{tweet.id}"
        if tweet.user
        else None,
    }


def serialize_user(user):
    return {
        "id": user.id,
        "name": user.name,
        "username": user.screen_name,
        "description": user.description,
        "followers_count": user.followers_count,
        "following_count": user.following_count,
        "tweet_count": user.statuses_count,
        "verified": user.verified,
        "created_at": user.created_at,
        "url": f"https://x.com/{user.screen_name}",
    }


def serialize_community(community):
    return {
        "id": community.id,
        "name": community.name,
        "description": community.description,
        "member_count": community.member_count,
        "is_member": community.is_member,
        "role": community.role,
        "join_policy": community.join_policy,
        "is_nsfw": community.is_nsfw,
        "url": f"https://x.com/i/communities/{community.id}",
    }


def serialize_list(user_list):
    return {
        "id": user_list.id,
        "name": user_list.name,
        "description": user_list.description,
        "member_count": user_list.member_count,
        "subscriber_count": user_list.subscriber_count,
        "mode": user_list.mode,
        "url": f"https://x.com/i/lists/{user_list.id}",
    }


def output_json(data):
    print(json.dumps(data, ensure_ascii=False, default=str))

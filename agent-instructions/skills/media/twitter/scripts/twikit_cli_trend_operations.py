import asyncio
from datetime import datetime, time, timedelta, timezone

from twikit_cli_authentication import get_client
from twikit_cli_serializers import output_json, serialize_tweet

SEARCH_PAGE_SIZE = 20
SEARCH_REQUEST_PAUSE_SECONDS = 2


def current_utc_date():
    return datetime.now(timezone.utc).date()


def build_daily_windows(today, days):
    return [
        (today - timedelta(days=offset), today - timedelta(days=offset - 1))
        for offset in range(days, 0, -1)
    ]


def utc_midnight_timestamp(day):
    return int(datetime.combine(day, time.min, tzinfo=timezone.utc).timestamp())


def count_or_zero(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def summarize_day(window_start, posts, per_day_limit):
    likes = [count_or_zero(getattr(post, "favorite_count", None)) for post in posts]
    views = [count_or_zero(getattr(post, "view_count", None)) for post in posts]
    top_post_url = None
    if posts:
        most_liked_post = posts[likes.index(max(likes))]
        top_post_url = serialize_tweet(most_liked_post)["url"]
    return {
        "date": window_start.isoformat(),
        "posts": len(posts),
        "capped": len(posts) >= per_day_limit,
        "likes": sum(likes),
        "views": sum(views),
        "top_post_url": top_post_url,
    }


async def paced_search_request(request):
    page = await request
    await asyncio.sleep(SEARCH_REQUEST_PAUSE_SECONDS)
    return page


async def collect_posts(client, query, limit):
    page = await paced_search_request(
        client.search_tweet(query, "Latest", count=SEARCH_PAGE_SIZE)
    )
    posts = list(page)
    while page and len(posts) < limit:
        page = await paced_search_request(page.next())
        posts.extend(page)
    return posts[:limit]


async def command_keyword_trend(args):
    client = await get_client()
    try:
        daily_summaries = []
        for window_start, window_end in build_daily_windows(
            current_utc_date(), args.days
        ):
            query = (
                f"{args.term} since_time:{utc_midnight_timestamp(window_start)}"
                f" until_time:{utc_midnight_timestamp(window_end)}"
            )
            posts = await collect_posts(client, query, args.per_day_limit)
            daily_summaries.append(
                summarize_day(window_start, posts, args.per_day_limit)
            )
        output_json(
            {
                "term": args.term,
                "per_day_limit": args.per_day_limit,
                "days": daily_summaries,
            }
        )
    except Exception as error:
        output_json(
            {
                "error": f"Keyword trend failed for '{args.term}': {error}",
                "term": args.term,
            }
        )


def register_subcommands(subparsers):
    keyword_trend_parser = subparsers.add_parser(
        "keyword-trend", help="Daily post volume for a search term"
    )
    keyword_trend_parser.add_argument("term", help="Search term")
    keyword_trend_parser.add_argument("--days", type=int, default=7)
    keyword_trend_parser.add_argument("--per-day-limit", type=int, default=50)


COMMAND_HANDLERS = {
    "keyword-trend": command_keyword_trend,
}
